import asyncio

from backend.app.agent.ds_agent.analyzers.base_analyzer import (
    Analyzer,
    parse_analysis_output,
)
from backend.app.agent.ds_agent.analyzers.registry import (
    AnalyzerDefinition,
    register_analyzer,
)
from backend.app.agent.ds_agent.analyzers.zzycnjc_opinion_analyzer_config import (
    OPINION_ANALYZER_SYSTEM_PROMPT,
    model_config,
)
from backend.app.agent.ds_agent.client import DeepSeekAgentClient
from backend.app.agent.tools import build_opinion_tools
from backend.app.opinion.opinion_model import OpinionAnalyzeResult, ProcessStatus
from backend.app.opinion.opinion_service import CompanyOpinionService
from backend.database.db import open_db_session, open_db_transaction

# AI 分析最大并发数
MAX_CONCURRENT_ANALYSIS = 25
_analysis_semaphore = asyncio.Semaphore(MAX_CONCURRENT_ANALYSIS)
# 进程内按详情ID互斥，防止同一详情重复分析（当前为单进程部署，不占用数据库连接）
_detail_locks: dict[int, asyncio.Lock] = {}


class ZzycnjcOpinionAnalyzer(Analyzer):
    """企业舆情分析器"""

    system_prompt = OPINION_ANALYZER_SYSTEM_PROMPT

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

    async def _analyze(self, detail: dict) -> tuple[str, str | None]:
        config = model_config
        tool_registry = build_opinion_tools()
        request_kwargs = {
            "max_tokens": config["max_tokens"],
            "response_format": config["response_format"],
            "temperature": config["temperature"],
            "top_p": config["top_p"],
            "stream": config["stream"],
        }
        if config.get("thinking"):
            request_kwargs["extra_body"] = {"thinking": config["thinking"]}
        async with DeepSeekAgentClient(
            api_key=config["api_key"],
            base_url=config["url"],
            model=config["model"],
            tools=tool_registry,
        ) as client:
            raw_result = await client.chat(
                self._build_messages(detail),
                tools=config.get("tools"),
                **request_kwargs,
            )
        return parse_analysis_output(raw_result)

    async def analyze(self, detail_id: int) -> OpinionAnalyzeResult:
        """根据舆情详情ID读取网页内容、AI分析、自动打标签并回写结果"""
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
                if not detail:
                    raise ValueError("详情不存在")
                if detail["process_status"] != ProcessStatus.UNPROCESSED:
                    return OpinionAnalyzeResult(
                        detail_id=detail_id,
                        processed=False,
                        process_status=detail["process_status"],
                        analysis_result=detail["analysis_result"],
                    )
                if not detail["url"]:
                    raise ValueError("详情缺少链接，无法分析")

                analysis_result, content_summary = await self._analyze(detail)

                # 分析过程中智能体可能已调用打标签工具，导致 version/process_status 变化，
                # 回写时在同一事务内重新读取最新版本；若已被人工确认（状态 2）则拒绝覆盖；
                # 最新标签数大于 0 时同时将网页内容整理总结覆盖写入 content 字段
                async with open_db_transaction() as tx:
                    await CompanyOpinionService().complete_analysis_result(
                        tx, detail_id, analysis_result, content_summary
                    )
                return OpinionAnalyzeResult(
                    detail_id=detail_id,
                    processed=True,
                    process_status=ProcessStatus.AI_PROCESSED,
                    analysis_result=analysis_result,
                )
        finally:
            lock.release()
            if _detail_locks.get(detail_id) is lock:
                _detail_locks.pop(detail_id, None)


register_analyzer(
    AnalyzerDefinition(
        key="zzycnjc_analyzer",
        name="产能企业舆情分析器",
        analyzer_cls=ZzycnjcOpinionAnalyzer,
    )
)
