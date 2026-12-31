from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.ds_agent.analyzers.registry import get_analyzer_registry
from backend.app.ai_provider.provider_registry import get_provider_definition_by_name
from backend.app.analyzer.analyzer_repository import DataOwnerAnalyzerRepository
from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.opinion.opinion_model import (
    OpinionAnalyzeResult,
    OpinionDetailItem,
    OpinionDetailStats,
    ProcessStatus,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_schema import OpinionDetailQueryParam
from backend.common.pagination import PageData, PaginationParam
from backend.database.db import open_db_session
from backend.utils.utils import page_mapper


class CompanyOpinionService:
    """企业舆情：详情查询、导出、AI 分析与状态处理"""

    async def detail_paginated(
        self,
        db: AsyncSession,
        query: OpinionDetailQueryParam,
        page_info: PaginationParam,
    ) -> PageData[OpinionDetailItem]:
        definition = get_provider_definition_by_name(query.ai_provider)
        if not definition:
            return page_mapper.build_page_data(
                dto_cls=OpinionDetailItem, pagination_param=page_info
            )
        rep = CompanyOpinionRepository(db)
        rows = await rep.paginated_details(query, page_info)
        total = await rep.count_details(query)
        return page_mapper.build_page_data(
            objs=rows,
            dto_cls=OpinionDetailItem,
            pagination_param=page_info,
            total=total,
        )

    async def detail_stats(
        self, db: AsyncSession, query: OpinionDetailQueryParam
    ) -> OpinionDetailStats:
        definition = get_provider_definition_by_name(query.ai_provider)
        if not definition:
            return OpinionDetailStats(tagged_company_count=0, tag_count=0)
        stats = await CompanyOpinionRepository(db).detail_stats(query)
        return OpinionDetailStats(**stats)

    async def export_details(
        self, db: AsyncSession, query: OpinionDetailQueryParam
    ) -> tuple[bytes, str]:
        rep = CompanyOpinionRepository(db)
        rows = await rep.list_details_for_export(query)
        # 导出成功后将本次导出的详情全部标记为已导出
        await rep.update_detail_status(
            [row["id"] for row in rows], ProcessStatus.EXPORTED
        )
        for row in rows:
            row["process_status"] = ProcessStatus.EXPORTED
        data_owner = await DataOwnerRepository(db).get_by_code(query.data_owner)
        data_owner_name = data_owner.name if data_owner else query.data_owner

        headers = [
            "企业名称",
            "统一信用代码",
            "搜索时间",
            "发现时间",
            "AI分析时间",
            "标题",
            "链接",
            "标签数",
            "分析结果",
            "处理状态",
            "标签",
        ]
        column_widths = [28, 22, 14, 20, 20, 40, 40, 10, 50, 14, 40]
        status_labels = {
            ProcessStatus.UNPROCESSED: "未处理",
            ProcessStatus.AI_PROCESSED: "AI处理",
            ProcessStatus.MANUAL_CONFIRMED: "人员处理",
            ProcessStatus.EXPORTED: "已导出",
        }

        header_font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill("solid", fgColor="409EFF")
        body_font = Font(name="微软雅黑", color="303133", size=10)
        thin_border = Border(
            left=Side(style="thin", color="D9D9D9"),
            right=Side(style="thin", color="D9D9D9"),
            top=Side(style="thin", color="D9D9D9"),
            bottom=Side(style="thin", color="D9D9D9"),
        )
        header_alignment = Alignment(horizontal="center", vertical="center")
        wrap_alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        center_alignment = Alignment(horizontal="center", vertical="center")

        records = []
        for row in rows:
            search_time = row["search_time"]
            if search_time is not None:
                search_time = search_time.strftime("%Y-%m-%d")
            create_time = row["create_time"]
            if create_time is not None:
                create_time = create_time.astimezone().strftime("%Y-%m-%d %H:%M:%S")
            analysis_time = row["analysis_time"]
            if analysis_time is not None:
                analysis_time = analysis_time.astimezone().strftime("%Y-%m-%d %H:%M:%S")
            records.append(
                [
                    row["company_name"],
                    row["company_credit_code"],
                    search_time,
                    create_time,
                    analysis_time,
                    row["title"] or "",
                    row["url"] or "",
                    row["tag_count"],
                    row["analysis_result"] or "",
                    status_labels.get(row["process_status"], row["process_status"]),
                    row["tags"] or "",
                ]
            )
        df = pd.DataFrame(records, columns=headers)

        centered_columns = {3, 4, 5, 8, 10}
        stripe_fill = PatternFill("solid", fgColor="F5F7FA")
        sheet_name = data_owner_name[:31]
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name=sheet_name)
            sheet = writer.sheets[sheet_name]
            sheet.row_dimensions[1].height = 28
            for col_index, width in enumerate(column_widths, start=1):
                sheet.column_dimensions[get_column_letter(col_index)].width = width
                cell = sheet.cell(row=1, column=col_index)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            for row_index in range(2, len(records) + 2):
                for col_index in range(1, len(headers) + 1):
                    cell = sheet.cell(row=row_index, column=col_index)
                    cell.font = body_font
                    cell.border = thin_border
                    cell.alignment = (
                        center_alignment
                        if col_index in centered_columns
                        else wrap_alignment
                    )
                    if row_index % 2 == 0:
                        cell.fill = stripe_fill
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
        filename = (
            f"{data_owner_name}-{query.ai_provider}-"
            f"{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
        )
        return buffer.getvalue(), filename

    async def update_detail_status(
        self, db: AsyncSession, ids: list[int], process_status: int
    ) -> None:
        await CompanyOpinionRepository(db).update_detail_status(ids, process_status)

    async def delete_details(self, db: AsyncSession, ids: list[int]) -> None:
        await CompanyOpinionRepository(db).delete_details(ids)

    async def complete_analysis_result(
        self,
        db: AsyncSession,
        detail_id: int,
        analysis_result: str,
        content_summary: str | None = None,
    ) -> None:
        """事务内重新读取最新版本并回写 AI 分析结果

        最新标签数大于 0 时，将网页内容整理总结覆盖写入详情 content 字段
        """
        rep = CompanyOpinionRepository(db)
        latest = await rep.get_detail_analysis_info(detail_id)
        if not latest:
            raise ValueError("详情不存在")
        if latest["process_status"] == ProcessStatus.MANUAL_CONFIRMED:
            raise ValueError("数据已被修改，请重试")
        content = (
            content_summary if latest["tag_count"] > 0 and content_summary else None
        )
        updated = await rep.update_detail_analysis_result(
            detail_id, latest["version"], analysis_result, content=content
        )
        if not updated:
            raise ValueError("数据已被修改，请重试")

    async def get_detail_analysis_info(
        self, db: AsyncSession, detail_id: int
    ) -> dict | None:
        return await CompanyOpinionRepository(db).get_detail_analysis_info(detail_id)

    async def analyze_opinion_detail(self, detail_id: int) -> OpinionAnalyzeResult:
        """根据详情所属数据归属选择对应的 AI 分析器执行分析"""
        async with open_db_session() as db:
            detail = await self.get_detail_analysis_info(db, detail_id)
            if not detail:
                raise ValueError("详情不存在")
            # 仅未处理（状态 0）的详情才执行 AI 分析
            if detail["process_status"] != ProcessStatus.UNPROCESSED:
                return OpinionAnalyzeResult(
                    detail_id=detail_id,
                    processed=False,
                    process_status=detail["process_status"],
                    analysis_result=detail["analysis_result"],
                )
            analyzer_key = await DataOwnerAnalyzerRepository(db).get_analyzer_key(
                detail["data_owner"]
            )
        # 数据归属未关联分析器时直接跳过，返回空结果
        if not analyzer_key:
            return OpinionAnalyzeResult(
                detail_id=detail_id,
                processed=False,
                process_status=detail["process_status"],
                analysis_result=detail["analysis_result"],
            )
        definition = get_analyzer_registry().get(analyzer_key)
        if not definition:
            raise ValueError("分析器不存在")

        analyzer = definition.analyzer_cls()
        return await analyzer.analyze(detail_id)
