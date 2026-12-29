from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backend.app.agent.ds_agent.opinion_analyzer import OpinionAnalyzer


@dataclass(frozen=True)
class AnalyzerDefinition:
    """分析器注册信息"""

    key: str
    name: str
    analyzer_cls: type[OpinionAnalyzer]


_ANALYZER_REGISTRY: dict[str, AnalyzerDefinition] = {}
_discovered = False


def register_analyzer(definition: AnalyzerDefinition) -> None:
    """注册单个分析器，key 重复时抛出异常"""
    if definition.key in _ANALYZER_REGISTRY:
        raise ValueError(f"分析器重复注册：{definition.key}")
    _ANALYZER_REGISTRY[definition.key] = definition


def _discover_analyzers() -> None:
    """自动发现并导入 analyzers 包下的所有分析器模块，模块导入时自行调用 register_analyzer"""
    global _discovered
    if _discovered:
        return
    _discovered = True

    package = importlib.import_module("backend.app.agent.ds_agent.analyzers")
    for module_info in pkgutil.iter_modules(package.__path__):
        if module_info.name == "registry" or module_info.name.startswith("_"):
            continue
        importlib.import_module(f"{package.__name__}.{module_info.name}")


def get_analyzer_registry() -> dict[str, AnalyzerDefinition]:
    _discover_analyzers()
    return _ANALYZER_REGISTRY
