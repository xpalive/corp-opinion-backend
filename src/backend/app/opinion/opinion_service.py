import json
from datetime import date, datetime, timedelta
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.ds_agent.analyzers.registry import get_analyzer_registry
from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import (
    get_provider_definition_by_name,
    get_provider_registry,
)
from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_mapper import DetailMapper
from backend.app.analyzer.analyzer_repository import DataOwnerAnalyzerRepository
from backend.app.company.company_repository import CompanyRepository
from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.opinion.opinion_model import (
    OpinionAnalyzeResult,
    OpinionCard,
    OpinionDetailItem,
    OpinionDetailStats,
    OpinionReference,
    OpinionResultDetail,
    ProcessStatus,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_schema import (
    OpinionDetailParam,
    OpinionDetailQueryParam,
    OpinionQueryParam,
    OpinionSearchParam,
)
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.prompt.prompt_service import PromptService
from backend.app.tag.tag_repository import TagRepository
from backend.common.pagination import PageData, PaginationParam
from backend.database.db import open_db_session, open_db_transaction
from backend.utils.utils import orm_mapper, page_mapper


class CompanyOpinionService:
    """企业舆情：编排搜索、持久化、查询、删除"""

    async def paginated(
        self,
        db: AsyncSession,
        query: OpinionQueryParam,
        page_info: PaginationParam,
    ) -> PageData[OpinionCard]:
        definition = get_provider_definition_by_name(query.ai_provider)
        if not definition:
            return page_mapper.build_page_data(
                dto_cls=OpinionCard, pagination_param=page_info
            )
        rep = CompanyOpinionRepository(db)
        rows = await rep.paginated(query, page_info)
        total = await rep.count(query)
        return page_mapper.build_page_data(
            objs=rows,
            dto_cls=OpinionCard,
            pagination_param=page_info,
            total=total,
        )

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

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = data_owner_name[:31]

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

        sheet.append(headers)
        sheet.row_dimensions[1].height = 28
        for col_index, width in enumerate(column_widths, start=1):
            sheet.column_dimensions[get_column_letter(col_index)].width = width
            cell = sheet.cell(row=1, column=col_index)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        centered_columns = {3, 4, 5, 8, 10}
        stripe_fill = PatternFill("solid", fgColor="F5F7FA")
        for row_index, row in enumerate(rows, start=2):
            search_time = row["search_time"]
            if search_time is not None:
                search_time = search_time.strftime("%Y-%m-%d")
            create_time = row["create_time"]
            if create_time is not None:
                create_time = create_time.astimezone().strftime("%Y-%m-%d %H:%M:%S")
            analysis_time = row["analysis_time"]
            if analysis_time is not None:
                analysis_time = analysis_time.astimezone().strftime("%Y-%m-%d %H:%M:%S")
            values = [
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
            sheet.append(values)
            for col_index, value in enumerate(values, start=1):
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

        buffer = BytesIO()
        workbook.save(buffer)
        filename = (
            f"{data_owner_name}-{query.ai_provider}-"
            f"{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
        )
        return buffer.getvalue(), filename

    async def detail(
        self, db: AsyncSession, param: OpinionDetailParam
    ) -> OpinionResultDetail:
        rep = CompanyOpinionRepository(db)
        result = await rep.get_result(param.result_id)
        if not result:
            raise ValueError("结果不存在")
        details = await rep.list_details(param.result_id)
        prompt = await self._render_prompt(
            db,
            result.company_name,
            result.data_category,
            result.prompt_id,
        )
        return OpinionResultDetail(
            **orm_mapper.to_dict(result),
            prompt=prompt,
            references=orm_mapper.list_to_dto(objs=details, dto_cls=OpinionReference),
        )

    async def delete_result(self, db: AsyncSession, result_id: int) -> None:
        await CompanyOpinionRepository(db).delete_result(result_id)

    async def update_detail_status(
        self, db: AsyncSession, ids: list[int], process_status: int
    ) -> None:
        await CompanyOpinionRepository(db).update_detail_status(ids, process_status)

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

    async def _resolve_keyword_names(
        self, session: AsyncSession, data_category: str | None
    ) -> str | None:
        """关键词数据分类转换为下属二级标签名称"""
        if not data_category:
            return None
        sub_tags = await TagRepository(session).list_sub_tags_by_category(data_category)
        return ",".join(tag.name for tag in sub_tags) or None

    async def _render_prompt(
        self,
        session: AsyncSession,
        company_name: str,
        data_category: str | None,
        prompt_id: int | None,
    ) -> str | None:
        if not prompt_id:
            return company_name
        prompt = await PromptRepository(session).get_by_id(prompt_id)
        if not prompt:
            return None
        placeholders = [company_name]
        keyword_names = await self._resolve_keyword_names(session, data_category)
        if keyword_names:
            placeholders.append(keyword_names)
        return PromptService.replace_placeholders(prompt.content, placeholders)

    async def search(self, param: OpinionSearchParam) -> int:
        async with open_db_session() as session:
            company = await CompanyRepository(session).get_by_id(param.company_id)
            if not company:
                raise ValueError("企业不存在")
            provider = await AiProviderRepository(session).get_by_id(param.provider_id)
            if not provider:
                raise ValueError("供应商不存在")
            definition = get_provider_registry().get(provider.ai_key)
            if not definition:
                raise ValueError("不支持的搜索供应商")

            # 已搜索且未到下次更新时间，直接返回已有结果
            existing = await CompanyOpinionRepository(session).get_result_by_company(
                company.company_credit_code,
                company.data_owner,
                definition.name,
            )
            if existing and not param.force:
                next_update_time = existing.next_update_time
                if isinstance(next_update_time, str):
                    next_update_time = date.fromisoformat(str(next_update_time)[:10])
                if date.today() < next_update_time:
                    return existing.id

            keyword_names = await self._resolve_keyword_names(
                session, param.data_category
            )

            if param.prompt_id:
                prompt = await PromptRepository(session).get_by_id(param.prompt_id)
                if not prompt:
                    raise ValueError("提示词不存在")
                placeholders = [company.company_name]
                if keyword_names:
                    placeholders.append(keyword_names)
                content = PromptService.replace_placeholders(
                    prompt.content, placeholders
                )
                role = "system" if prompt.prompt_type == "系统提示词" else "user"
            else:
                content = company.company_name
                role = "user"

        company_id = company.id
        company_name = company.company_name
        company_credit_code = company.company_credit_code
        data_owner = company.data_owner
        provider_key = provider.ai_key
        provider_config = provider.config
        provider_name = definition.name
        searcher_cls = definition.searcher_cls

        searcher: Searcher = searcher_cls(json.loads(provider_config))

        # ai search
        search_result = await searcher.search(content, role)

        today = date.today()
        result = {
            "company_id": company_id,
            "company_name": company_name,
            "company_credit_code": company_credit_code,
            "content": search_result.content,
            "finish_reason": search_result.finish_reason,
            "usage": search_result.usage,
            "data_owner": data_owner,
            "ai_provider": provider_name,
            "search_time": today,
            "next_update_time": today + timedelta(days=param.next_update_days),
            "data_category": param.data_category,
            "prompt_id": param.prompt_id,
        }
        return await self._save_search_result(
            provider_key, result, search_result.references
        )

    async def _save_search_result(
        self,
        provider_key: str,
        result: dict,
        references: list[dict],
    ) -> int:
        definition = get_provider_registry().get(provider_key)
        if not definition or not definition.detail_mapper_cls:
            raise ValueError("未配置该供应商的持久化实现")
        async with open_db_transaction() as session:
            mapper: DetailMapper = definition.detail_mapper_cls()
            details = [mapper.build_detail(ref) for ref in references]
            return await CompanyOpinionRepository(session).save_search_result(
                result, details
            )
