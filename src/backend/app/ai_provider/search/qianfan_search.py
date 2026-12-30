import json

import httpx

from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_model import SearchResult


class QianfanSearcher(Searcher):
    """百度千帆 AI 搜索远程接口调用"""

    async def search(self, content: str, role: str = "user") -> SearchResult:
        body = {
            "messages": [{"content": content, "role": role}],
            **self._body,
            "enable_corner_markers": True,
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(self._url, json=body, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]
        return SearchResult(
            content=choice["message"]["content"],
            finish_reason=choice["finish_reason"],
            usage=json.dumps(data.get("usage", {}), ensure_ascii=False),
            references=data.get("references") or [],
        )
