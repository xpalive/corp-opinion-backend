from abc import ABC, abstractmethod

from backend.app.ai_provider.search.search_model import SearchResult


class Searcher(ABC):
    """AI 搜索供应商基类"""

    @abstractmethod
    async def search(self, content: str, role: str = "user") -> SearchResult:
        """执行 AI 搜索并返回统一结果"""
