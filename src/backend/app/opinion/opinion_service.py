import json
from datetime import date, datetime, timedelta
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import (
    get_provider_definition_by_name,
    get_provider_registry,
)
from backend.app.ai_provider.search.base_repository import BasePersistRepository
from backend.app.company.company_repository import CompanyRepository
from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.opinion.opinion_detail_tag_repository import OpinionDetailTagRepository
from backend.app.opinion.opinion_model import (
    OpinionCard,
    OpinionDetailItem,
    OpinionDetailTag,
    OpinionReference,
    OpinionResultDetail,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_schema import (
    OpinionDetailParam,
    OpinionDetailQueryParam,
    OpinionDetailTagParam,
    OpinionQueryParam,
    OpinionSearchParam,
)
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.prompt.prompt_service import PromptService
from backend.app.tag.tag_model import SubTagDB, TagDB
from backend.app.tag.tag_repository import TagRepository
from backend.common.pagination import PageData, PaginationParam


class CompanyOpinionService:
    """企业舆情：编排搜索、持久化、查询、删除"""

    def __init__(
        self,
        session: AsyncSession,
        company_rep: CompanyRepository,
        provider_rep: AiProviderRepository,
        prompt_rep: PromptRepository,
        opinion_rep: CompanyOpinionRepository,
        persist_repos: dict[str, BasePersistRepository],
        tag_rep: TagRepository,
        detail_tag_rep: OpinionDetailTagRepository,
        data_owner_rep: DataOwnerRepository,
    ):
        self.session = session
        self.company_rep = company_rep
        self.provider_rep = provider_rep
        self.prompt_rep = prompt_rep
        self.opinion_rep = opinion_rep
        self.persist_repos = persist_repos
        self.tag_rep = tag_rep
        self.detail_tag_rep = detail_tag_rep
        self.data_owner_rep = data_owner_rep

    @staticmethod
    def _build_page(
        items: list, total: int, page_info: PaginationParam
    ) -> PageData:
        return PageData(
            items=items,
            total=total,
            page=page_info.page,
            size=page_info.size,
            total_pages=(total + page_info.size - 1) // page_info.size,
        )

    async def paginated(
        self, query: OpinionQueryParam, page_info: PaginationParam
    ) -> PageData[OpinionCard]:
        definition = get_provider_definition_by_name(query.ai_provider)
        if not definition:
            return self._build_page([], 0, page_info)
        rows = await self.opinion_rep.paginated(
            self.session, query.data_owner, query.ai_provider, page_info
        )
        total = await self.opinion_rep.count(
            self.session, query.data_owner, query.ai_provider
        )
        return self._build_page(
            [OpinionCard(**row) for row in rows], total, page_info
        )

    async def detail_paginated(
        self, query: OpinionDetailQueryParam, page_info: PaginationParam
    ) -> PageData[OpinionDetailItem]:
        definition = get_provider_definition_by_name(query.ai_provider)
        if not definition:
            return self._build_page([], 0, page_info)
        rows = await self.opinion_rep.paginated_details(
            self.session, query, page_info
        )
        total = await self.opinion_rep.count_details(self.session, query)
        return self._build_page(
            [OpinionDetailItem(**row) for row in rows], total, page_info
        )

    async def export_details(
        self, query: OpinionDetailQueryParam
    ) -> tuple[bytes, str]:
        rows = await self.opinion_rep.list_details_for_export(self.session, query)
        data_owner = await self.data_owner_rep.get_by_code(query.data_owner)
        data_owner_name = data_owner.name if data_owner else query.data_owner

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = data_owner_name[:31]

        headers = [
            "企业名称",
            "统一信用代码",
            "搜索时间",
            "标题",
            "链接",
            "标签数",
            "分析结果",
            "处理状态",
            "标签",
        ]
        column_widths = [28, 22, 14, 40, 40, 10, 50, 14, 40]
        status_labels = {0: "未处理", 1: "AI处理", 2: "人员处理"}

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

        centered_columns = {3, 6, 8}
        stripe_fill = PatternFill("solid", fgColor="F5F7FA")
        for row_index, row in enumerate(rows, start=2):
            search_time = row["search_time"]
            if search_time is not None:
                search_time = search_time.strftime("%Y-%m-%d")
            values = [
                row["company_name"],
                row["company_credit_code"],
                search_time,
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
                    center_alignment if col_index in centered_columns else wrap_alignment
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

    async def detail(self, param: OpinionDetailParam) -> OpinionResultDetail:
        result = await self.opinion_rep.get_result(self.session, param.result_id)
        if not result:
            raise ValueError("结果不存在")
        details = await self.opinion_rep.list_details(
            self.session, param.result_id
        )
        prompt = await self.render_prompt(
            result["company_name"],
            result.get("data_category"),
            result.get("prompt_id"),
        )
        return OpinionResultDetail(
            **result,
            prompt=prompt,
            references=[OpinionReference(**row) for row in details],
        )

    async def delete_result(self, result_id: int) -> None:
        async with self.session.begin():
            await self.opinion_rep.delete_result(self.session, result_id)

    async def update_detail_status(
        self, ids: list[int], process_status: int
    ) -> None:
        async with self.session.begin():
            await self.opinion_rep.update_detail_status(
                self.session, ids, process_status
            )

    async def update_detail_analysis_result(
        self, detail_id: int, analysis_result: str
    ) -> None:
        async with self.session.begin():
            await self.opinion_rep.update_detail_analysis_result(
                self.session, detail_id, analysis_result
            )

    async def list_detail_tags(self, detail_id: int) -> list[OpinionDetailTag]:
        rows = await self.detail_tag_rep.list_by_detail(self.session, detail_id)
        return [OpinionDetailTag(**row) for row in rows]

    async def add_detail_tag(
        self,
        detail_id: int,
        param: OpinionDetailTagParam,
        process_status: int = 2,
    ) -> OpinionDetailTag:
        async with self.session.begin():
            tag = await self.tag_rep.get_by_id(TagDB, param.tag_id)
            if not tag:
                raise ValueError("一级标签不存在")
            sub_tag = await self.tag_rep.get_by_id(SubTagDB, param.sub_tag_id)
            if not sub_tag:
                raise ValueError("二级标签不存在")
            if sub_tag.tag_id != tag.id:
                raise ValueError("二级标签不属于所选一级标签")
            detail = await self.opinion_rep.get_detail(self.session, detail_id)
            if not detail:
                raise ValueError("详情不存在")
            row = await self.detail_tag_rep.add(
                self.session,
                detail_id,
                data_category=param.data_category,
                tag_id=tag.id,
                tag_name=tag.name,
                sub_tag_id=sub_tag.id,
                sub_tag_name=sub_tag.name,
            )
            if not row:
                raise ValueError("该标签已打，请勿重复打标签")
            updated = await self.opinion_rep.update_detail_tag_count(
                self.session,
                detail_id,
                detail["version"],
                1,
                process_status=process_status,
            )
            if not updated:
                raise ValueError("数据已被修改，请重试")
        return OpinionDetailTag(**row)

    async def remove_detail_tag(self, id: int) -> None:
        async with self.session.begin():
            tag_row = await self.detail_tag_rep.get_by_id(self.session, id)
            if not tag_row:
                raise ValueError("标签不存在")
            detail = await self.opinion_rep.get_detail(
                self.session, tag_row["detail_id"]
            )
            if not detail:
                raise ValueError("详情不存在")
            await self.detail_tag_rep.delete(self.session, id)
            updated = await self.opinion_rep.update_detail_tag_count(
                self.session, detail["id"], detail["version"], -1, process_status=2
            )
            if not updated:
                raise ValueError("数据已被修改，请重试")

    async def _resolve_keyword_names(self, data_category: str | None) -> str | None:
        """关键词数据分类转换为下属二级标签名称"""
        if not data_category:
            return None
        sub_tags = await self.tag_rep.list_sub_tags_by_category(data_category)
        return ",".join(tag.name for tag in sub_tags) or None

    async def render_prompt(
        self, company_name: str, data_category: str | None, prompt_id: int | None
    ) -> str | None:
        """根据企业名称、关键词数据分类、提示词主键还原搜索时传入的提示词"""
        if not prompt_id:
            return company_name
        prompt = await self.prompt_rep.get_by_id(prompt_id)
        if not prompt:
            return None
        placeholders = [company_name]
        keyword_names = await self._resolve_keyword_names(data_category)
        if keyword_names:
            placeholders.append(keyword_names)
        return PromptService.replace_placeholders(prompt.content, placeholders)

    async def search(self, param: OpinionSearchParam) -> int:
        company = await self.company_rep.get_by_id(param.company_id)
        if not company:
            raise ValueError("企业不存在")
        provider = await self.provider_rep.get_by_id(param.provider_id)
        if not provider:
            raise ValueError("供应商不存在")
        definition = get_provider_registry().get(provider.ai_key)
        if not definition:
            raise ValueError("不支持的搜索供应商")

        # 已搜索且未到下次更新时间，直接返回已有结果
        existing = await self.opinion_rep.get_result_by_company(
            self.session,
            company.company_credit_code,
            company.data_owner,
            definition.name,
        )
        if existing and not param.force:
            next_update_time = existing["next_update_time"]
            if isinstance(next_update_time, str):
                next_update_time = date.fromisoformat(str(next_update_time)[:10])
            if date.today() < next_update_time:
                return existing["id"]

        keyword_names = await self._resolve_keyword_names(param.data_category)

        if param.prompt_id:
            prompt = await self.prompt_rep.get_by_id(param.prompt_id)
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
        searcher = definition.searcher_cls(json.loads(provider.config))
        search_result = await searcher.search(content, role)

        today = date.today()
        result = {
            "company_id": company.id,
            "company_name": company.company_name,
            "company_credit_code": company.company_credit_code,
            "content": search_result.content,
            "finish_reason": search_result.finish_reason,
            "usage": search_result.usage,
            "data_owner": company.data_owner,
            "ai_provider": definition.name,
            "search_time": today,
            "next_update_time": today + timedelta(days=param.next_update_days),
            "data_category": param.data_category,
            "prompt_id": param.prompt_id,
        }
        persist_rep = self.persist_repos.get(provider.ai_key)
        if not persist_rep:
            raise ValueError("未配置该供应商的持久化实现")
        details = [
            persist_rep.build_detail(ref) for ref in search_result.references
        ]
        return await persist_rep.save(result, details)
