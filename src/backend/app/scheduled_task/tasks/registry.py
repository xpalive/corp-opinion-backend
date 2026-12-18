from dataclasses import dataclass
from functools import lru_cache

from pydantic import BaseModel


@dataclass(frozen=True)
class TaskDefinition:
    """任务类型注册信息"""

    key: str
    name: str
    config_model: type[BaseModel]


_TASK_REGISTRY: dict[str, TaskDefinition] = {}


def register_task(definition: TaskDefinition) -> None:
    """注册单个任务类型，key 重复时抛出异常"""
    if definition.key in _TASK_REGISTRY:
        raise ValueError(f"任务类型重复注册：{definition.key}")
    _TASK_REGISTRY[definition.key] = definition


@lru_cache(maxsize=1)
def _load_task_modules() -> None:
    from backend.app.scheduled_task import tasks  # noqa: F401


def get_task_registry() -> dict[str, TaskDefinition]:
    _load_task_modules()
    return _TASK_REGISTRY
