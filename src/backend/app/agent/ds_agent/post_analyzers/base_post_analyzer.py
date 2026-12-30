import json
import re
from abc import ABC, abstractmethod

from backend.app.opinion.opinion_cache_model import OpinionCacheResult
from backend.app.opinion.opinion_model import OpinionAnalyzeResult

# 分析结果与内容总结的最大字数
MAX_ANALYSIS_TEXT_LENGTH = 3000


def parse_analysis_output(raw: str) -> tuple[str, str | None]:
    """解析模型输出的 JSON，返回（分析结果，网页内容整理总结）

    解析失败时退回为纯文本分析结果，不写入内容总结
    """
    text = raw.strip()
    fence_match = re.match(
        r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL | re.IGNORECASE
    )
    if fence_match:
        text = fence_match.group(1).strip()

    data = None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                data = json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                data = None

    if isinstance(data, dict) and isinstance(data.get("analysis_result"), str):
        analysis_result = data["analysis_result"].strip()[:MAX_ANALYSIS_TEXT_LENGTH]
        summary = data.get("content_summary")
        content_summary = (
            summary.strip()[:MAX_ANALYSIS_TEXT_LENGTH]
            if isinstance(summary, str) and summary.strip()
            else None
        )
        return analysis_result, content_summary
    return text[:MAX_ANALYSIS_TEXT_LENGTH], None


class PostAnalyzer(ABC):
    """AI 分析器基类，子类实现 analyze 后自注册"""

    system_prompt: str = ""

    def __init__(self, model: str | None = None) -> None:
        self.model = model

    @abstractmethod
    async def analyze(self, id: int) -> OpinionCacheResult:
        """根据舆情缓存ID执行 AI 分析"""
