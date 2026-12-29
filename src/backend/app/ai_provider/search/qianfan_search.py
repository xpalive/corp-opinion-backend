import json

import httpx

from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_model import SearchResult


class QianfanSearcher(Searcher):
    """百度千帆 AI 搜索远程接口调用"""

    def __init__(self, config: dict):
        self._url = config["url"]
        self._api_key = config["api_key"]
        # 除 url、api_key 外的配置项作为请求体参数
        self._body = {k: v for k, v in config.items() if k not in ("url", "api_key")}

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
