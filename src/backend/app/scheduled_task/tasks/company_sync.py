import asyncio
import random

from pydantic import BaseModel

from backend.app.company.company_model import Company
from backend.app.company.company_schema import CompanyQueryParam
from backend.app.company.company_service import CompanyService
from backend.app.scheduled_task.scheduled_task_runtime import TaskRunContext
from backend.app.scheduled_task.tasks.registry import TaskDefinition, register_task
from backend.common.pagination import PageData, PaginationParam
from backend.database.db import open_db_session


class CompanySyncTaskConfig(BaseModel):
    """企业名称同步任务"""
    

async def run_company_sync(
    config: CompanySyncTaskConfig, ctx: TaskRunContext
) -> None:
    serv = CompanyService()
    param = CompanyQueryParam()

    page_indx: int = 1
    page_size: int = 100
    attempted_ids: set[int] = set()
    count: int = 0
    # 每处理 5-9 条数据随机停顿 1-3 秒，避免请求过于密集
    sleep_every: int = random.randint(5, 9)
    sleep_count: int = 0
    while not ctx.stop_requested():
        async with open_db_session() as db:
            pageData: PageData[Company] = await serv.paginated(
                db,
                query=param,
                page_info=PaginationParam(page=page_indx, size=page_size),
            )
        if pageData.total <= 0 or page_indx > pageData.total_pages:
            break
        records = pageData.items
        pending = [item for item in records if item.id not in attempted_ids]
        if not pending:
            break
        for item in pending:
            if ctx.stop_requested():
                break
            attempted_ids.add(item.id)
            count += 1
            ctx.set_current(count, pageData.total, item.company_name, "", "")
            try:
                await serv.remote_update_name(company_id=item.id)
                ctx.mark_success()
            except Exception as e:  # noqa: BLE001
                ctx.mark_failed(item.company_name, str(e))
            sleep_count += 1
            if sleep_count >= sleep_every:
                await asyncio.sleep(random.uniform(1, 3))
                sleep_count = 0
                sleep_every = random.randint(5, 9)

        page_indx += 1

    attempted_ids.clear()


register_task(
    TaskDefinition(
        key="company_sync",
        name="企业名称同步",
        config_model=CompanySyncTaskConfig,
        runner=run_company_sync,
    )
)
