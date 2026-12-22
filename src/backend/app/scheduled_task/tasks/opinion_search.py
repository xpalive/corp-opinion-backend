from pydantic import BaseModel, Field

from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import get_provider_registry
from backend.app.company.company_repository import CompanyRepository
from backend.app.company.company_schema import CompanyQueryParam
from backend.app.opinion.opinion_detail_tag_repository import (
    OpinionDetailTagRepository,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_schema import OpinionSearchParam
from backend.app.opinion.opinion_service import CompanyOpinionService
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.prompt.prompt_service import PromptService
from backend.app.scheduled_task.scheduled_task_runtime import TaskRunContext
from backend.app.scheduled_task.tasks.registry import TaskDefinition, register_task
from backend.app.tag.tag_repository import TagRepository


class OpinionSearchTaskConfig(BaseModel):
    """企业舆情搜索任务配置"""

    data_owner: str = Field(description="数据归属")
    provider_id: int = Field(description="AI搜索供应商主键")
    data_category: str = Field(description="关键词数据分类")
    prompt_id: int = Field(description="提示词主键")


async def run_opinion_search(
    config: OpinionSearchTaskConfig, ctx: TaskRunContext
) -> None:
    company_rep = CompanyRepository(db=ctx.db, dbtrans=ctx.dbtrans)
    provider_rep = AiProviderRepository(db=ctx.db, dbtrans=ctx.dbtrans)
    prompt_rep = PromptRepository(db=ctx.db, dbtrans=ctx.dbtrans)
    tag_rep = TagRepository(db=ctx.db, dbtrans=ctx.dbtrans)

    provider = await provider_rep.get_by_id(config.provider_id)
    if not provider:
        raise ValueError("AI搜索供应商不存在")
    prompt = await prompt_rep.get_by_id(config.prompt_id)
    if not prompt:
        raise ValueError("提示词不存在")

    companies = await company_rep.list_all(
        CompanyQueryParam(data_owner=config.data_owner)
    )
    subs = await tag_rep.list_sub_tags_by_category(config.data_category)
    keyword = ",".join(sub.name for sub in subs)

    serv = CompanyOpinionService(
        session=ctx.db,
        company_rep=company_rep,
        provider_rep=provider_rep,
        prompt_rep=prompt_rep,
        opinion_rep=CompanyOpinionRepository(),
        persist_repos={
            definition.key: definition.persist_repo_cls(dbtrans=ctx.dbtrans)
            for definition in get_provider_registry().values()
        },
        tag_rep=tag_rep,
        detail_tag_rep=OpinionDetailTagRepository(),
    )
    total = len(companies)
    for index, company in enumerate(companies, start=1):
        if ctx.stop_requested():
            break
        placeholders = [company.company_name]
        if keyword:
            placeholders.append(keyword)
        content = PromptService.replace_placeholders(prompt.content, placeholders)
        ctx.set_current(index, total, company.company_name, provider.ai_name, content)
        try:
            await serv.search(
                OpinionSearchParam(
                    company_id=company.id,
                    provider_id=config.provider_id,
                    prompt_id=config.prompt_id,
                    data_category=config.data_category or None,
                )
            )
            ctx.mark_success()
        except Exception as e:  # noqa: BLE001
            ctx.mark_failed(company.company_name, str(e))


register_task(
    TaskDefinition(
        key="opinion_search",
        name="企业舆情搜索",
        config_model=OpinionSearchTaskConfig,
        runner=run_opinion_search,
    )
)
