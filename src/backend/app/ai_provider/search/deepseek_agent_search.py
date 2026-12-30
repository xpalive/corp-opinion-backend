from openai import AsyncOpenAI

from backend.app.ai_provider.search.base_search import Searcher
from backend.app.ai_provider.search.search_model import SearchResult

# 本地工具调用最大轮次
MAX_TOOL_ROUNDS = 5

# AsyncOpenAI 支持的标准请求参数，其余配置项通过 extra_body 传给 DeepSeek
OPENAI_PARAMS = {
    "model",
    "max_tokens",
    "response_format",
    "temperature",
    "top_p",
}


class DeepSeekAgentSearcher(Searcher):
    """深度求索 AI 搜索（AsyncOpenAI 实现）"""

    async def search(self, content: str, role: str = "user") -> SearchResult:
        messages: list[dict] = [{"content": content, "role": role}]
        # 拆分标准参数、DeepSeek 扩展参数与工具
        base_body = {k: v for k, v in self._body.items() if k != "tools"}
        base_body.setdefault("stream", False)
        extra_body = {
            k: v
            for k, v in base_body.items()
            if k not in OPENAI_PARAMS and k not in ("stream", "model")
        }
        openai_params = {
            k: v
            for k, v in base_body.items()
            if k in OPENAI_PARAMS and k != "model"
        }
        model = base_body.get("model")
        request_tools = self._build_request_tools()

        async with AsyncOpenAI(
            api_key=self._api_key, base_url=self._url, timeout=300
        ) as client:
            for _ in range(MAX_TOOL_ROUNDS + 1):
                kwargs: dict = {"model": model, "messages": messages, **openai_params}
                kwargs["stream"] = base_body.get("stream", False)
                if request_tools:
                    kwargs["tools"] = request_tools
                if extra_body:
                    kwargs["extra_body"] = extra_body
                completion = await client.chat.completions.create(**kwargs)
                data = completion.model_dump()

                choice = data["choices"][0]
                message = choice["message"]
                tool_calls = message.get("tool_calls") or []
                if not tool_calls:
                    return self._build_search_result(choice, data)

                # 回填模型工具调用意图，再逐个执行本地工具
                messages.append(
                    completion.choices[0].message.model_dump(exclude_none=True)
                )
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
