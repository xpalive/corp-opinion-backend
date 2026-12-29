import json
from datetime import date

import httpx

from backend.app.agent.ds_agent.tools import FunctionToolRegistry
from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_model import SearchResult

# 本地工具调用最大轮次
MAX_TOOL_ROUNDS = 5


class DeepSeekSearcher(Searcher):
    """深度求索 AI 搜索远程接口调用"""

    def __init__(self, config: dict):
        self._url = config["url"]
        self._api_key = config["api_key"]
        # 除 url、api_key 外的配置项作为请求体参数
        self._body = {k: v for k, v in config.items() if k not in ("url", "api_key")}
        self._tools = self._build_local_tools()

    @staticmethod
    def _build_local_tools() -> FunctionToolRegistry:
        """构建搜索阶段可用的本地工具"""
        registry = FunctionToolRegistry()

        @registry.tool(
            name="get_current_date",
            description="获取当前日期（格式：YYYY-MM-DD）",
        )
        async def get_current_date() -> dict:
            return {"date": date.today().strftime("%Y-%m-%d")}

        return registry

    def _build_request_tools(self) -> list[dict]:
        """合并配置中的内置联网工具与本地工具，按名称去重"""
        local_tools = self._tools.to_openai_tools()
        local_names = {tool["function"]["name"] for tool in local_tools}
        request_tools = [
            tool
            for tool in self._body.get("tools") or []
            if tool.get("name") not in local_names
        ]
        request_tools.extend(local_tools)
        return request_tools

    @staticmethod
    def _build_search_result(choice: dict, data: dict) -> SearchResult:
        """解析最终消息为统一的搜索结果"""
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

    async def search(self, content: str, role: str = "user") -> SearchResult:
        messages: list[dict] = [{"content": content, "role": role}]
        # 除 tools 外的配置项作为每轮请求的固定参数
        base_body = {k: v for k, v in self._body.items() if k != "tools"}
        base_body.setdefault("stream", False)
        request_tools = self._build_request_tools()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

        async with httpx.AsyncClient(timeout=300) as client:
            for _ in range(MAX_TOOL_ROUNDS + 1):
                body = {"messages": messages, **base_body}
                if request_tools:
                    body["tools"] = request_tools
                resp = await client.post(self._url, json=body, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                if "choices" not in data:
                    error = data.get("error")
                    message = (
                        error.get("message")
                        if isinstance(error, dict) and error.get("message")
                        else data
                    )
                    raise ValueError(f"DeepSeek 搜索接口返回异常：{message}")

                choice = data["choices"][0]
                message = choice["message"]
                tool_calls = message.get("tool_calls") or []
                if not tool_calls:
                    return self._build_search_result(choice, data)

                # 回填模型工具调用意图，再逐个执行本地工具
                messages.append(message)
                for tool_call in tool_calls:
                    function = tool_call.get("function") or {}
                    result = await self._tools.execute(
                        function.get("name", ""), function.get("arguments")
                    )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.get("id"),
                            "content": result,
                        }
                    )

        raise RuntimeError(
            f"本地工具调用超过最大轮次（{MAX_TOOL_ROUNDS} 次），请检查工具调用逻辑"
        )
