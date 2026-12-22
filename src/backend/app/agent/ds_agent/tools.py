import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass
from types import UnionType
from typing import Any, Union, get_args, get_origin, get_type_hints


@dataclass
class LocalTool:
    """本地可被模型调用的函数定义"""

    name: str
    description: str
    parameters: dict[str, Any]
    func: Callable[..., Any]


def _annotation_to_schema(annotation: Any) -> dict[str, Any]:
    """将 Python 类型注解转换为 JSON Schema，用于生成 function call 参数定义"""
    if annotation is inspect.Parameter.empty:
        return {"type": "string"}

    origin = get_origin(annotation)
    if origin is Union or isinstance(annotation, UnionType):
        args = [arg for arg in get_args(annotation) if arg is not type(None)]
        if args:
            return _annotation_to_schema(args[0])
        return {"type": "string"}
    if origin is list or annotation is list:
        args = get_args(annotation)
        item_schema = _annotation_to_schema(args[0]) if args else {"type": "string"}
        return {"type": "array", "items": item_schema}
    if origin is dict or annotation is dict:
        return {"type": "object"}

    mapping = {
        str: "string",
        int: "integer",
        float: "number",
        bool: "boolean",
        list: "array",
        dict: "object",
    }
    return {"type": mapping.get(annotation, "string")}


def build_parameters_schema(func: Callable[..., Any]) -> dict[str, Any]:
    """根据函数签名生成 OpenAI function call 的 parameters JSON Schema"""
    signature = inspect.signature(func)
    try:
        type_hints = get_type_hints(func)
    except Exception:  # noqa: BLE001
        type_hints = {}

    properties: dict[str, Any] = {}
    required: list[str] = []
    for name, param in signature.parameters.items():
        if param.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue
        annotation = type_hints.get(name, param.annotation)
        properties[name] = _annotation_to_schema(annotation)
        if param.default is inspect.Parameter.empty:
            required.append(name)
        else:
            properties[name]["default"] = param.default

    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "required": required,
    }
    return schema


class FunctionToolRegistry:
    """本地 function call 工具注册表

    用法：
        registry = FunctionToolRegistry()

        @registry.tool(description="查询企业信息")
        async def get_company(company_id: int) -> dict:
            ...

        client = DeepSeekAgentClient(tools=registry)
    """

    def __init__(self) -> None:
        self._tools: dict[str, LocalTool] = {}

    def add(
        self,
        func: Callable[..., Any],
        *,
        name: str | None = None,
        description: str | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> LocalTool:
        tool_name = name or func.__name__
        if tool_name in self._tools:
            raise ValueError(f"本地工具重复注册：{tool_name}")
        tool = LocalTool(
            name=tool_name,
            description=description or (inspect.getdoc(func) or ""),
            parameters=parameters or build_parameters_schema(func),
            func=func,
        )
        self._tools[tool_name] = tool
        return tool

    def tool(
        self,
        name: str | None = None,
        description: str | None = None,
        parameters: dict[str, Any] | None = None,
    ):
        """装饰器：注册本地函数为可被模型调用的工具"""

        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            self.add(
                func,
                name=name,
                description=description,
                parameters=parameters,
            )
            return func

        return decorator

    def get(self, name: str) -> LocalTool | None:
        return self._tools.get(name)

    def to_openai_tools(self) -> list[dict[str, Any]]:
        """转换为 OpenAI chat.completions 的 tools 参数结构"""
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in self._tools.values()
        ]

    async def execute(self, name: str, arguments: str | dict[str, Any] | None) -> str:
        """执行本地工具并将返回值序列化为字符串"""
        tool = self._tools.get(name)
        if not tool:
            return json.dumps({"error": f"未注册本地工具：{name}"}, ensure_ascii=False)

        if isinstance(arguments, str):
            try:
                kwargs = json.loads(arguments) if arguments.strip() else {}
            except json.JSONDecodeError as e:
                return json.dumps(
                    {"error": f"工具参数 JSON 解析失败：{e}"}, ensure_ascii=False
                )
        elif isinstance(arguments, dict):
            kwargs = arguments
        else:
            kwargs = {}

        if not isinstance(kwargs, dict):
            return json.dumps(
                {"error": "工具参数必须为 JSON 对象"}, ensure_ascii=False
            )

        try:
            result = tool.func(**kwargs)
            if inspect.isawaitable(result):
                result = await result
        except Exception as e:  # noqa: BLE001
            return json.dumps(
                {"error": f"本地工具 {name} 执行失败：{e}"}, ensure_ascii=False
            )

        if isinstance(result, str):
            return result
        return json.dumps(result, ensure_ascii=False, default=str)
