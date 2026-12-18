import json

from backend.app.scheduled_task.scheduled_task_model import (
    ScheduledTask,
    TaskTypeOption,
)
from backend.app.scheduled_task.scheduled_task_repository import (
    ScheduledTaskRepository,
)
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
                )
            )
        return result

    def _validate_config(self, param: ScheduledTaskParam) -> str:
        definition = get_task_registry().get(param.task_type)
        if not definition:
            raise ValueError("不支持的任务类型")
        try:
            config = definition.config_model.model_validate(param.config)
        except Exception as e:  # noqa: BLE001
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

    async def delete(self, id: int) -> None:
        await self.rep.delete(id)
