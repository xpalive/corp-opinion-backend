import json
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.ds_agent.post_analyzers.registry import (
    get_analyzer_registry as get_post_analyzer_registry,
)
from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import (
    get_provider_definition_by_name,
    get_provider_registry,
)
from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_mapper import DetailMapper
from backend.app.company.company_repository import CompanyRepository
from backend.app.opinion.opinion_cache_model import (
    CacheProcessStatus,
    OpinionCacheStatus,
    OpinionResultCacheDB,
)
from backend.app.opinion.opinion_cache_repository import (
    OpinionResultCacheRepository,
)
from backend.app.opinion.opinion_model import (
    OpinionCard,
    OpinionReference,
    OpinionResultDetail,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_schema import (
    OpinionDetailParam,
    OpinionQueryParam,
    OpinionSearchParam,
)
from backend.app.post_analyzer.post_analyzer_repository import (
    DataOwnerPostAnalyzerRepository,
)
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.prompt.prompt_service import PromptService
from backend.app.tag.tag_repository import TagRepository
from backend.common.pagination import PageData, PaginationParam
from backend.database.db import open_db_session, open_db_transaction
from backend.utils.utils import orm_mapper, page_mapper


class OpinionCacheService:
    """企业舆情 AI 搜索及缓存结果查询"""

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
        rep = OpinionResultCacheRepository(db)
        rows = await rep.paginated(query, page_info)
        total = await rep.count(query)
        return page_mapper.build_page_data(
            objs=rows,
            dto_cls=OpinionCard,
            pagination_param=page_info,
            total=total,
        )

    async def detail(
        self, db: AsyncSession, param: OpinionDetailParam
    ) -> OpinionResultDetail:
        cache_rep = OpinionResultCacheRepository(db)
        result = await cache_rep.get_by_id(param.result_id)
        if not result:
            raise ValueError("结果不存在")
        details = await cache_rep.list_details(param.result_id)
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
        await OpinionResultCacheRepository(db).delete_result(result_id)

    async def get_detail(self, db: AsyncSession, id: int) -> OpinionResultCacheDB | None:
        """获取缓存舆情结果"""
        return await OpinionResultCacheRepository(db).get_by_id(id)

    async def get_status(self, db: AsyncSession, id: int) -> OpinionCacheStatus:
        """获取缓存舆情处理状态及后置筛选器分析结果"""
        result = await OpinionResultCacheRepository(db).get_by_id(id)
        if not result:
            raise ValueError("结果不存在")
        return OpinionCacheStatus(
            id=result.id,
            process_status=result.process_status,
            analysis_result=result.analysis_result,
        )

    async def post_ai_analyze_processed(
        self, db: AsyncSession, id: int, analysis_result: str | None = None
    ) -> int:
        """保存后置筛选器分析结果并标记已处理，返回最终处理状态"""
        cache_rep = OpinionResultCacheRepository(db)
        result = await cache_rep.get_by_id(id)
        if not result:
            raise ValueError("缓存舆情不存在")
        process_status = (
            CacheProcessStatus.PROCESSED_MIGRATED
            if result.process_status == CacheProcessStatus.PROCESSED_MIGRATED
            else CacheProcessStatus.PROCESSED_NOT_MIGRATED
        )
        await cache_rep.update_process_status(
            id,
            process_status,
            analysis_result=analysis_result,
        )
        return process_status

    async def move_to_result(self, db: AsyncSession, id: int) -> int:
        """将缓存舆情结果及详情迁移到正式结果表"""
        cache_rep = OpinionResultCacheRepository(db)
        result = await cache_rep.get_by_id(id)
        if not result:
            raise ValueError("缓存舆情不存在")
        details = await cache_rep.list_details(id)
        result_data = orm_mapper.to_dict(result)
        result_data.pop("id", None)
        result_data.pop("process_status", None)
        result_data.pop("analysis_result", None)
        detail_rows = []
        for detail in details:
            row = orm_mapper.to_dict(detail)
            row.pop("id", None)
            row.pop("result_id", None)
            detail_rows.append(row)
        result_id = await CompanyOpinionRepository(db).save_search_result(
            result_data, detail_rows
        )
        await cache_rep.update_process_status(
            id, CacheProcessStatus.PROCESSED_MIGRATED
        )
        return result_id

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

            # 已搜索且未到下次更新时间，直接返回缓存结果
            existing = await OpinionResultCacheRepository(session).get_by_company(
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
        result_id = await self._save_search_result(
            provider_key, result, search_result.references
        )
        # 数据归属配置了后置 AI 筛选器时，使用对应筛选器处理当前缓存数据
        async with open_db_session() as db:
            post_analyzer_key = await DataOwnerPostAnalyzerRepository(
                db
            ).get_analyzer_key(data_owner)
        if post_analyzer_key:
            definition = get_post_analyzer_registry().get(post_analyzer_key)
            if not definition:
                raise ValueError("筛选器不存在")
            await definition.analyzer_cls().analyze(result_id)
        return result_id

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
            return await OpinionResultCacheRepository(session).save_search_result(
                result, details
            )
