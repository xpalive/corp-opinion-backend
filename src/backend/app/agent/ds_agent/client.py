from typing import Any

from openai import AsyncOpenAI

from backend.core.conf import settings

from .tools import FunctionToolRegistry


class DeepSeekAgentClient:
    """DeepSeek 智能体客户端：使用 openai SDK 接入，支持本地 function call 扩展"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        *,
        tools: FunctionToolRegistry | None = None,
        max_tool_rounds: int = 5,
        timeout: float | None = None,
    ) -> None:
        self.api_key = api_key or settings.DS_AGENT_API_KEY
        self.base_url = base_url or settings.DS_AGENT_BASE_URL
        self.model = model or settings.DS_AGENT_MODEL
        if not self.api_key:
            raise ValueError("缺少 DeepSeek 智能体 api_key，请配置 DS_AGENT_API_KEY")
        self.max_tool_rounds = max_tool_rounds
        self.tools = tools or FunctionToolRegistry()
        self._client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=timeout,
        )

    def register_tool(
        self,
        func=None,
        *,
        name: str | None = None,
        description: str | None = None,
        parameters: dict[str, Any] | None = None,
    ):
        """注册本地 function call 工具，支持直接传函数或作为装饰器使用"""
        if func is None:
            return self.tools.tool(
                name=name, description=description, parameters=parameters
            )
        self.tools.add(func, name=name, description=description, parameters=parameters)
        return func

    def _build_request_tools(
        self, extra_tools: list[dict[str, Any]] | None
    ) -> list[dict[str, Any]]:
        request_tools = self.tools.to_openai_tools()
        if extra_tools:
            existing_names = {
                tool["function"]["name"]
                for tool in request_tools
                if tool.get("type") == "function"
            }
            for tool in extra_tools:
                function = tool.get("function") if isinstance(tool, dict) else None
                if function and function.get("name") in existing_names:
                    continue
                request_tools.append(tool)
        return request_tools

    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] | None = "auto",
        max_tool_rounds: int | None = None,
        **kwargs: Any,
    ) -> str:
        """发起对话；模型返回 tool_calls 时自动调用本地工具并将结果回填继续对话"""
        conversation = [dict(message) for message in messages]
        request_tools = self._build_request_tools(tools)
        rounds = max_tool_rounds if max_tool_rounds is not None else self.max_tool_rounds

        for _ in range(rounds + 1):
            request_kwargs: dict[str, Any] = {
                "model": model or self.model,
                "messages": conversation,
                **kwargs,
            }
            if request_tools:
                request_kwargs["tools"] = request_tools
                if tool_choice is not None:
                    request_kwargs["tool_choice"] = tool_choice

            completion = await self._client.chat.completions.create(**request_kwargs)
            message = completion.choices[0].message

            if not message.tool_calls:
                return message.content or ""

            conversation.append(message.model_dump(exclude_none=True))
            for tool_call in message.tool_calls:
                result = await self.tools.execute(
                    tool_call.function.name, tool_call.function.arguments
                )
                conversation.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )

        raise RuntimeError(
            f"本地 function call 超过最大轮次（{rounds} 次），请检查工具调用逻辑"
        )

    async def close(self) -> None:
        await self._client.close()

    async def __aenter__(self) -> "DeepSeekAgentClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()


def create_client(**kwargs: Any) -> DeepSeekAgentClient:
    """创建 DeepSeek 智能体客户端实例"""
    return DeepSeekAgentClient(**kwargs)
