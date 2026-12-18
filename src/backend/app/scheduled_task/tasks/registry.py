from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True)
class TaskDefinition:
    """任务类型注册信息"""

    key: str
    name: str
    config_model: type[BaseModel]
    runner: Callable[..., Awaitable[None]] | None = None


_TASK_REGISTRY: dict[str, TaskDefinition] = {}


def register_task(definition: TaskDefinition) -> None:
    """注册单个任务类型，key 重复时抛出异常"""
    if definition.key in _TASK_REGISTRY:
        raise ValueError(f"任务类型重复注册：{definition.key}")
    _TASK_REGISTRY[definition.key] = definition


def get_task_registry() -> dict[str, TaskDefinition]:
    # 延迟导入任务模块，由各模块自行调用 register_task 完成注册
    from backend.app.scheduled_task import tasks  # noqa: F401

    return _TASK_REGISTRY
