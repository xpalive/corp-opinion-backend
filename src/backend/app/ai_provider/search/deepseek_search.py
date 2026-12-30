import httpx

from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_model import SearchResult

# 本地工具调用最大轮次
MAX_TOOL_ROUNDS = 5


class DeepSeekSearcher(Searcher):
    """深度求索 AI 搜索远程接口调用"""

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
