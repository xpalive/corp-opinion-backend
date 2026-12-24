from pydantic import BaseModel, Field

from backend.app.agent.ds_agent.opinion_analyzer import analyze_opinion_detail
from backend.app.opinion import create_company_opinion_service
from backend.app.opinion.opinion_model import OpinionDetailItem
from backend.app.opinion.opinion_schema import OpinionDetailQueryParam
from backend.app.scheduled_task.scheduled_task_runtime import TaskRunContext
from backend.app.scheduled_task.tasks.registry import TaskDefinition, register_task
from backend.common.pagination import PageData, PaginationParam


class OpinionAiAnalysisTaskConfig(BaseModel):
    """企业舆情Ai分析任务配置"""

    data_owner: str = Field(description="数据归属")
    provider_id: int = Field(description="AI搜索供应商主键")


async def run_opinion_ai_analysis(
    config: OpinionAiAnalysisTaskConfig, ctx: TaskRunContext
) -> None:
    serv = create_company_opinion_service(ctx.db, ctx.dbtrans)
    provider = await serv.provider_rep.get_by_id(config.provider_id)
    if not provider:
        raise ValueError("AI搜索供应商不存在")

    param = OpinionDetailQueryParam(
        data_owner=config.data_owner,
        ai_provider=provider.ai_name,
        process_status=[0],
    )

    page_indx: int = 1
    page_size: int = 10
    attempted_ids: set[int] = set()
    pageData: PageData[OpinionDetailItem] = await serv.detail_paginated(
        query=param, page_info=PaginationParam(page=page_indx, size=page_size)
    )
    count: int = 0
    while (
        not ctx.stop_requested()
        and pageData
        and pageData.total > 0
        and page_indx <= pageData.total_pages
    ):
        records = pageData.items
        pending = [item for item in records if item.id not in attempted_ids]
        if not pending:
            break
        for item in enumerate(pending, start=1):
            if ctx.stop_requested():
                break
            attempted_ids.add(item.id)
            count += 1
            ctx.set_current(count, pageData.total, item.company_name, "", "")
            try:
                await analyze_opinion_detail(
                    db=ctx.db, dbtrans=ctx.dbtrans, detail_id=item.id
                )
                ctx.mark_success()
            except Exception as e:  # noqa: BLE001
                ctx.mark_failed(item.company_name, str(e))

        page_indx += 1
        pageData: PageData[OpinionDetailItem] = await serv.detail_paginated(
            query=param, page_info=PaginationParam(page=page_indx, size=page_size)
        )

    attempted_ids.clear()


register_task(
    TaskDefinition(
        key="opinion_ai_analysis",
        name="企业舆情Ai分析",
        config_model=OpinionAiAnalysisTaskConfig,
        runner=run_opinion_ai_analysis,
    )
)
