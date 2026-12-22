import json
from datetime import date, timedelta

from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import (
    get_provider_definition_by_name,
    get_provider_registry,
)
from backend.app.ai_provider.search.base_repository import BasePersistRepository
from backend.app.company.company_repository import CompanyRepository
from backend.app.opinion.opinion_model import (
    OpinionCard,
    OpinionDetailItem,
    OpinionReference,
    OpinionResultDetail,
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


class CompanyOpinionService:
    """企业舆情：编排搜索、持久化、查询、删除"""

    def __init__(
        self,
        company_rep: CompanyRepository,
        provider_rep: AiProviderRepository,
        prompt_rep: PromptRepository,
        opinion_rep: CompanyOpinionRepository,
        persist_repos: dict[str, BasePersistRepository],
        tag_rep: TagRepository,
    ):
        self.company_rep = company_rep
        self.provider_rep = provider_rep
        self.prompt_rep = prompt_rep
        self.opinion_rep = opinion_rep
        self.persist_repos = persist_repos
        self.tag_rep = tag_rep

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
            query.data_owner, query.ai_provider, page_info
        )
        total = await self.opinion_rep.count(query.data_owner, query.ai_provider)
        return self._build_page(
            [OpinionCard(**row) for row in rows], total, page_info
        )

    async def detail_paginated(
        self, query: OpinionDetailQueryParam, page_info: PaginationParam
    ) -> PageData[OpinionDetailItem]:
        definition = get_provider_definition_by_name(query.ai_provider)
        if not definition:
            return self._build_page([], 0, page_info)
        rows = await self.opinion_rep.paginated_details(query, page_info)
        total = await self.opinion_rep.count_details(query)
        return self._build_page(
            [OpinionDetailItem(**row) for row in rows], total, page_info
        )

    async def detail(self, param: OpinionDetailParam) -> OpinionResultDetail:
        result = await self.opinion_rep.get_result(param.result_id)
        if not result:
            raise ValueError("结果不存在")
        details = await self.opinion_rep.list_details(param.result_id)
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
        await self.opinion_rep.delete_result(result_id)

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
