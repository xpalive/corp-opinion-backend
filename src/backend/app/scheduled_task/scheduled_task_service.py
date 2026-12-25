import json

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.scheduled_task.scheduled_task_model import (
    ScheduledTask,
    TaskExecutionInfo,
    TaskRuntime,
    TaskTypeOption,
)
from backend.app.scheduled_task.scheduled_task_repository import (
    ScheduledTaskRepository,
)
from backend.app.scheduled_task.scheduled_task_scheduler import task_scheduler
from backend.app.scheduled_task.scheduled_task_schema import ScheduledTaskParam
from backend.app.scheduled_task.tasks.registry import get_task_registry


class ScheduledTaskService:
    async def list_types(self) -> list[TaskTypeOption]:
        return [
            TaskTypeOption(key=definition.key, name=definition.name)
            for definition in get_task_registry().values()
        ]

    async def list_all(
        self, db: AsyncSession, name: str | None = None
    ) -> list[ScheduledTask]:
        registry = get_task_registry()
        result = []
        rows = await ScheduledTaskRepository(db).list_all(name)
        for row in rows:
            definition = registry.get(row.task_type)
            runtime = task_scheduler.get_runtime(row.id)
            result.append(
                ScheduledTask(
                    id=row.id,
                    name=row.name,
                    task_type=row.task_type,
                    task_type_name=definition.name if definition else row.task_type,
                    cron_expression=row.cron_expression,
                    cron_description=row.cron_description,
                    config=json.loads(row.config or "{}"),
                    enabled=row.enabled,
                    runtime_status=runtime.status,
                    next_run_time=runtime.next_run_time,
                )
            )
        return result

    async def get_execution_task(
        self, db: AsyncSession, id: int
    ) -> TaskExecutionInfo | None:
        row = await ScheduledTaskRepository(db).get_by_id(id)
        if not row:
            return None
        return TaskExecutionInfo(
            id=row.id,
            task_type=row.task_type,
            config=row.config,
            enabled=row.enabled,
        )

    def _validate_config(self, param: ScheduledTaskParam) -> str:
        definition = get_task_registry().get(param.task_type)
        if not definition:
            raise ValueError("不支持的任务类型")
        try:
            config = definition.config_model.model_validate(param.config)
        except Exception as e:
            raise ValueError(f"任务配置校验失败：{e}") from e
        return json.dumps(config.model_dump(), ensure_ascii=False)

    async def create(self, db: AsyncSession, param: ScheduledTaskParam) -> int:
        config = self._validate_config(param)
        obj = await ScheduledTaskRepository(db).add(
            name=param.name,
            task_type=param.task_type,
            cron_expression=param.cron_expression,
            cron_description=param.cron_description,
            config=config,
            enabled=param.enabled,
        )
        return obj.id

    async def update(
        self, db: AsyncSession, id: int, param: ScheduledTaskParam
    ) -> None:
        config = self._validate_config(param)
        await ScheduledTaskRepository(db).update(
            id,
            name=param.name,
            task_type=param.task_type,
            cron_expression=param.cron_expression,
            cron_description=param.cron_description,
            config=config,
            enabled=param.enabled,
        )
        # 配置变更后停止已启动的任务，需要重新启动
        if task_scheduler.get_runtime(id).status != "stopped":
            task_scheduler.stop_task(id)

    async def delete(self, db: AsyncSession, id: int) -> None:
        await ScheduledTaskRepository(db).delete(id)
        task_scheduler.remove_task(id)

    async def _get_task_row(self, db: AsyncSession, id: int):
        row = await ScheduledTaskRepository(db).get_by_id(id)
        if not row:
            raise ValueError("任务不存在")
        return row.id, row.enabled, row.cron_expression

    async def start_task(self, db: AsyncSession, id: int) -> None:
        task_id, enabled, cron_expression = await self._get_task_row(db, id)
        if not enabled:
            raise ValueError("配置状态为禁用，无法启动")
        if task_scheduler.get_runtime(task_id).status != "stopped":
            raise ValueError("任务已在等待运行或运行中")
        task_scheduler.start_task(task_id, cron_expression)

    async def stop_task(self, db: AsyncSession, id: int) -> None:
        await self._get_task_row(db, id)
        task_scheduler.stop_task(id)

    async def run_now(self, db: AsyncSession, id: int) -> None:
        task_id, enabled, _ = await self._get_task_row(db, id)
        if not enabled:
            raise ValueError("配置状态为禁用，无法执行")
        task_scheduler.trigger_task(task_id)

    async def interrupt_task(self, db: AsyncSession, id: int) -> None:
        await self._get_task_row(db, id)
        task_scheduler.interrupt_task(id)

    async def runtime(self, id: int) -> TaskRuntime:
        return task_scheduler.get_runtime(id)
