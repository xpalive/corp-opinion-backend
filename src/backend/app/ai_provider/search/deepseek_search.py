import json

import httpx

from backend.app.ai_provider.search.search_types import SearchResult


class DeepSeekSearcher:
    """深度求索 AI 搜索远程接口调用"""

    def __init__(self, config: dict):
        self._url = config["url"]
        self._api_key = config["api_key"]
        # 除 url、api_key 外的配置项作为请求体参数
        self._body = {k: v for k, v in config.items() if k not in ("url", "api_key")}

    async def search(self, content: str, role: str = "user") -> SearchResult:
        body = {
            "messages": [{"content": content, "role": role}],
            **self._body,
        }
        body.setdefault("stream", False)
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        async with httpx.AsyncClient(timeout=300) as client:
            resp = await client.post(self._url, json=body, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]
        message = choice["message"]
        content_text = message.get("content") or ""

        # annotations 按 url 去重，同一 url 仅保留第一条
        references_by_url: dict[str, dict] = {}
        for annotation in message.get("annotations") or []:
            if annotation.get("type") != "url_citation":
                continue
            citation = annotation.get("url_citation") or {}
            url = citation.get("url")
            if not url or url in references_by_url:
                continue
            references_by_url[url] = {
                "type": annotation.get("type"),
                "url": url,
                "title": citation.get("title"),
                "content": None,
            }

        return SearchResult(
            content=content_text,
            finish_reason=choice["finish_reason"],
            usage=json.dumps(data.get("usage", {}), ensure_ascii=False),
            references=list(references_by_url.values()),
        )
