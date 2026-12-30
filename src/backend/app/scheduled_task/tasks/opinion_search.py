from pydantic import BaseModel, Field

from backend.app.ai_provider.ai_provider_service import AiProviderService
from backend.app.company.company_model import Company
from backend.app.company.company_schema import CompanyQueryParam
from backend.app.company.company_service import CompanyService
from backend.app.opinion.opinion_cache_service import OpinionCacheService
from backend.app.opinion.opinion_schema import OpinionSearchParam
from backend.app.prompt.prompt_service import PromptService
from backend.app.scheduled_task.scheduled_task_runtime import TaskRunContext
from backend.app.scheduled_task.tasks.registry import TaskDefinition, register_task
from backend.app.tag.tag_service import TagService
from backend.common.pagination import PageData, PaginationParam
from backend.database.db import open_db_session


class OpinionSearchTaskConfig(BaseModel):
    """企业舆情搜索任务配置"""

    data_owner: str = Field(description="数据归属")
    provider_id: int = Field(description="AI搜索供应商主键")
    data_category: str = Field(description="关键词数据分类")
    prompt_id: int = Field(description="提示词主键")


async def run_opinion_search(
    config: OpinionSearchTaskConfig, ctx: TaskRunContext
) -> None:
    serv = OpinionCacheService()
    query = CompanyQueryParam(data_owner=config.data_owner)
    page_indx: int = 1
    page_size: int = 100

    async with open_db_session() as db:
        provider = await AiProviderService().get_by_id(db, config.provider_id)
        if not provider:
            raise ValueError("AI搜索供应商不存在")
        prompt = await PromptService().get_by_id(db, config.prompt_id)
        if not prompt:
            raise ValueError("提示词不存在")

        subs = await TagService().list_sub_tags_by_category(
            db, config.data_category
        )
    keyword = ",".join(sub.name for sub in subs)
    count: int = 0
    while not ctx.stop_requested():
        async with open_db_session() as db:
            page_data: PageData[Company] = await CompanyService().paginated(
                db, query, PaginationParam(page=page_indx, size=page_size)
            )
        if page_data.total <= 0 or page_indx > page_data.total_pages:
            break
        for company in page_data.items:
            if ctx.stop_requested():
                break
            count += 1
            placeholders = [company.company_name]
            if keyword:
                placeholders.append(keyword)
            content = PromptService.replace_placeholders(prompt.content, placeholders)
            ctx.set_current(
                count, page_data.total, company.company_name, provider.ai_name, content
            )
            try:
                await serv.search(
                    OpinionSearchParam(
                        company_id=company.id,
                        provider_id=config.provider_id,
                        prompt_id=config.prompt_id,
                        data_category=config.data_category or None,
                    ),
                )
                ctx.mark_success()
            except Exception as e:  # noqa: BLE001
                ctx.mark_failed(company.company_name, str(e))

        page_indx += 1


register_task(
    TaskDefinition(
        key="opinion_search",
        name="企业舆情搜索",
        config_model=OpinionSearchTaskConfig,
        runner=run_opinion_search,
    )
)
