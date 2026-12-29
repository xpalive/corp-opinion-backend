import asyncio
import json
import re

from backend.app.agent.ds_agent.client import DeepSeekAgentClient
from backend.app.agent.ds_agent.prompts import OPINION_ANALYZER_SYSTEM_PROMPT
from backend.app.agent.tools import build_opinion_tools
from backend.app.opinion.opinion_model import ProcessStatus
from backend.app.opinion.opinion_service import CompanyOpinionService
from backend.database.db import open_db_session, open_db_transaction

# DeepSeek 模型内置的网页读取能力，需要配置在请求的 tools 中
DEEPSEEK_READ_URL_TOOL = {"type": "deepseek_read_url", "name": "deepseek_read_url"}

# AI 分析最大并发数
MAX_CONCURRENT_ANALYSIS = 25
_analysis_semaphore = asyncio.Semaphore(MAX_CONCURRENT_ANALYSIS)
# 进程内按详情ID互斥，防止同一详情重复分析（当前为单进程部署，不占用数据库连接）
_detail_locks: dict[int, asyncio.Lock] = {}
# 分析结果与网页内容总结的最大字数
MAX_ANALYSIS_TEXT_LENGTH = 3000


def _parse_analysis_output(raw: str) -> tuple[str, str | None]:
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


class OpinionAnalyzer:
    """企业舆情 AI 分析器基类，子类可覆盖 system_prompt 后自注册"""

    system_prompt: str = OPINION_ANALYZER_SYSTEM_PROMPT

    def __init__(self, model: str | None = None) -> None:
        self.model = model

    def _build_messages(self, detail: dict) -> list[dict]:
        return [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": (
                    f"舆情详情ID：{detail['id']}\n"
                    f"企业名称：{detail['company_name']}\n"
                    f"统一社会信用代码：{detail['company_credit_code']}\n"
                    f"网页标题：{detail['title'] or ''}\n"
                    f"网页链接：{detail['url']}\n"
                    f"关键词数据分类：{detail['data_category'] or ''}"
                ),
            },
        ]

    async def analyze(self, detail: dict) -> tuple[str, str | None]:
        """根据详情信息调用模型分析，返回（分析结果，网页内容整理总结）"""
        tool_registry = build_opinion_tools()
        async with DeepSeekAgentClient(tools=tool_registry, model=self.model) as client:
            raw_result = await client.chat(
                self._build_messages(detail),
                tools=[DEEPSEEK_READ_URL_TOOL],
            )
        return _parse_analysis_output(raw_result)


async def analyze_opinion_detail(
    detail_id: int,
    model: str | None = None,
) -> dict:
    """根据舆情详情ID读取网页内容、AI分析并自动打标签"""
    # 局部导入避免与 analyzer 模块的初始化顺序产生循环依赖
    from backend.app.agent.ds_agent.analyzers.registry import get_analyzer_registry
    from backend.app.analyzer.analyzer_repository import DataOwnerAnalyzerRepository

    lock = _detail_locks.get(detail_id)
    if lock is None:
        lock = asyncio.Lock()
        _detail_locks[detail_id] = lock
    if lock.locked():
        raise ValueError("该详情正在分析中，请勿重复操作")
    await lock.acquire()
    try:
        async with _analysis_semaphore:
            # 读事务用完即释放，外部模型调用不占用数据库连接
            async with open_db_session() as db:
                detail = await CompanyOpinionService().get_detail_analysis_info(
                    db, detail_id
                )
                analyzer_key = (
                    await DataOwnerAnalyzerRepository(db).get_analyzer_key(
                        detail["data_owner"]
                    )
                    if detail
                    else None
                )
            if not detail:
                raise ValueError("详情不存在")
            if detail["process_status"] != ProcessStatus.UNPROCESSED:
                return {
                    "detail_id": detail_id,
                    "processed": False,
                    "process_status": detail["process_status"],
                    "analysis_result": detail["analysis_result"],
                }
            if not detail["url"]:
                raise ValueError("详情缺少链接，无法分析")
            # 数据归属未关联分析器时直接跳过，返回空结果
            if not analyzer_key:
                return {
                    "detail_id": detail_id,
                    "processed": False,
                    "process_status": detail["process_status"],
                    "analysis_result": detail["analysis_result"],
                }
            definition = get_analyzer_registry().get(analyzer_key)
            if not definition:
                raise ValueError("分析器不存在")

            analyzer = definition.analyzer_cls(model=model)
            analysis_result, content_summary = await analyzer.analyze(detail)

            # 分析过程中智能体可能已调用打标签工具，导致 version/process_status 变化，
            # 回写时在同一事务内重新读取最新版本；若已被人工确认（状态 2）则拒绝覆盖；
            # 最新标签数大于 0 时同时将网页内容整理总结覆盖写入 content 字段
            async with open_db_transaction() as tx:
                await CompanyOpinionService().complete_analysis_result(
                    tx, detail_id, analysis_result, content_summary
                )
            return {
                "detail_id": detail_id,
                "processed": True,
                "process_status": ProcessStatus.AI_PROCESSED,
                "analysis_result": analysis_result,
            }
    finally:
        lock.release()
        if _detail_locks.get(detail_id) is lock:
            _detail_locks.pop(detail_id, None)
