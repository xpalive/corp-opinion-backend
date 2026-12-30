from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_mapper import DetailMapper
from backend.core.conf import settings


@dataclass(frozen=True)
class ProviderDefinition:
    """供应商注册信息"""

    key: str
    name: str
    config_template_path: str
    searcher_cls: Searcher
    detail_mapper_cls: DetailMapper


_PROVIDER_REGISTRY: dict[str, ProviderDefinition] = {}


def register_provider(definition: ProviderDefinition) -> None:
    """注册单个 AI 搜索供应商，key 重复时抛出异常"""
    if definition.key in _PROVIDER_REGISTRY:
        raise ValueError(f"AI 供应商重复注册：{definition.key}")
    _PROVIDER_REGISTRY[definition.key] = definition


@lru_cache(maxsize=1)
def _load_provider_modules() -> None:
    # 导入供应商模块，由各模块自行调用 register_provider 完成注册
    from backend.app.ai_provider import providers  # noqa: F401


def get_provider_registry() -> dict[str, ProviderDefinition]:
    _load_provider_modules()
    return _PROVIDER_REGISTRY


def get_provider_definition_by_name(name: str) -> ProviderDefinition | None:
    for definition in get_provider_registry().values():
        if definition.name == name:
            return definition
    return None


def load_config_template(config_template_path: str) -> str:
    """按相对路径读取供应商默认配置模版 JSONC 文件"""
    path = Path(settings.AI_PROVIDER_CONFIG_ROOT) / config_template_path
    return path.read_text(encoding="utf-8")
