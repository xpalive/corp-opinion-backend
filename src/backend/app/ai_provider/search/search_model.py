from dataclasses import dataclass, field


@dataclass
class SearchResult:
    """各搜索供应商统一返回结构"""

    content: str
    finish_reason: str
    usage: dict = field(default_factory=dict)
    references: list[dict] = field(default_factory=list)
