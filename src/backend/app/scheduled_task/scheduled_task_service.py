import json

from backend.app.scheduled_task.scheduled_task_model import (
    ScheduledTask,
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
    def __init__(self, rep: ScheduledTaskRepository):
        self.rep = rep

    async def list_types(self) -> list[TaskTypeOption]:
        return [
            TaskTypeOption(key=definition.key, name=definition.name)
            for definition in get_task_registry().values()
        ]

    async def list_all(self, name: str | None = None) -> list[ScheduledTask]:
        registry = get_task_registry()
        result = []
        for row in await self.rep.list_all(name):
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

    def _validate_config(self, param: ScheduledTaskParam) -> str:
        definition = get_task_registry().get(param.task_type)
        if not definition:
            raise ValueError("不支持的任务类型")
        try:
            config = definition.config_model.model_validate(param.config)
        except Exception as e:
            raise ValueError(f"任务配置校验失败：{e}") from e
        return json.dumps(config.model_dump(), ensure_ascii=False)

    async def create(self, param: ScheduledTaskParam) -> int:
        config = self._validate_config(param)
        obj = await self.rep.add(
            name=param.name,
            task_type=param.task_type,
            cron_expression=param.cron_expression,
            cron_description=param.cron_description,
            config=config,
            enabled=param.enabled,
        )
        return obj.id

    async def update(self, id: int, param: ScheduledTaskParam) -> None:
        config = self._validate_config(param)
        await self.rep.update(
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

    async def delete(self, id: int) -> None:
        task_scheduler.remove_task(id)
        await self.rep.delete(id)

    async def start_task(self, id: int) -> None:
        row = await self.rep.get_by_id(id)
        if not row:
            raise ValueError("任务不存在")
        if not row.enabled:
            raise ValueError("配置状态为禁用，无法启动")
        if task_scheduler.get_runtime(id).status != "stopped":
            raise ValueError("任务已在等待运行或运行中")
        task_scheduler.start_task(row.id, row.cron_expression)

    async def stop_task(self, id: int) -> None:
        row = await self.rep.get_by_id(id)
        if not row:
            raise ValueError("任务不存在")
        task_scheduler.stop_task(id)

    async def run_now(self, id: int) -> None:
        row = await self.rep.get_by_id(id)
        if not row:
            raise ValueError("任务不存在")
        if not row.enabled:
            raise ValueError("配置状态为禁用，无法执行")
        task_scheduler.trigger_task(id)

    async def runtime(self, id: int) -> TaskRuntime:
        return task_scheduler.get_runtime(id)
