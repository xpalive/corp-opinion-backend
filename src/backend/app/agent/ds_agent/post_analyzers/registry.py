from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backend.app.agent.ds_agent.post_analyzers.base_post_analyzer import (
        PostAnalyzer,
    )


@dataclass(frozen=True)
class PostAnalyzerDefinition:
    """分析器注册信息"""

    key: str
    name: str
    analyzer_cls: type[PostAnalyzer]


_POST_ANALYZER_REGISTRY: dict[str, PostAnalyzerDefinition] = {}
_discovered = False


def register_analyzer(definition: PostAnalyzerDefinition) -> None:
    """注册单个分析器，key 重复时抛出异常"""
    if definition.key in _POST_ANALYZER_REGISTRY:
        raise ValueError(f"分析器重复注册：{definition.key}")
    _POST_ANALYZER_REGISTRY[definition.key] = definition


def _discover_analyzers() -> None:
    """自动发现并导入 analyzers 包下的所有分析器模块，模块导入时自行调用 register_analyzer"""
    global _discovered
    if _discovered:
        return
    _discovered = True

    package = importlib.import_module("backend.app.agent.ds_agent.post_analyzers")
    for module_info in pkgutil.iter_modules(package.__path__):
        if module_info.name == "registry" or module_info.name.startswith("_"):
            continue
        importlib.import_module(f"{package.__name__}.{module_info.name}")


def get_analyzer_registry() -> dict[str, PostAnalyzerDefinition]:
    _discover_analyzers()
    return _POST_ANALYZER_REGISTRY
