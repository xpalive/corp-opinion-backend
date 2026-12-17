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

        # annotations 按 url 去重，保留首次出现顺序
        references = []
        seen_urls: set[str] = set()
        for annotation in message.get("annotations") or []:
            if annotation.get("type") != "url_citation":
                continue
            citation = annotation.get("url_citation") or {}
            url = citation.get("url")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            references.append(
                {
                    "type": annotation.get("type"),
                    "url": url,
                    "title": citation.get("title"),
                }
            )

        return SearchResult(
            content=message["content"],
            finish_reason=choice["finish_reason"],
            usage=json.dumps(data.get("usage", {}), ensure_ascii=False),
            references=references,
        )
