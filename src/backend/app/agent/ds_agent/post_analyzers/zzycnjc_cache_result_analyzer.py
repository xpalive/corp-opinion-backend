import asyncio

from backend.app.agent.ds_agent.client import DeepSeekAgentClient
from backend.app.agent.ds_agent.post_analyzers.base_post_analyzer import (
    PostAnalyzer,
    parse_analysis_output,
)
from backend.app.agent.ds_agent.post_analyzers.registry import (
    PostAnalyzerDefinition,
    register_analyzer,
)
from backend.app.agent.ds_agent.post_analyzers.zzycnjc_cache_result_analyzer_config import (
    SYSTEM_PROMPT,
    model_config,
)
from backend.app.agent.tools import build_opinion_cache_tools
from backend.app.opinion.opinion_cache_model import (
    CacheProcessStatus,
    OpinionCacheResult,
    OpinionResultCacheDB,
)
from backend.app.opinion.opinion_cache_service import OpinionCacheService
from backend.database.db import open_db_session, open_db_transaction

# AI 分析最大并发数
MAX_CONCURRENT_ANALYSIS = 25
_analysis_semaphore = asyncio.Semaphore(MAX_CONCURRENT_ANALYSIS)
# 进程内按缓存ID互斥，防止同一缓存重复分析（当前为单进程部署，不占用数据库连接）
_detail_locks: dict[int, asyncio.Lock] = {}


class ZzycnjcCacheResultPostAnalyzer(PostAnalyzer):
    """企业舆情缓存结果筛选分析器"""

    system_prompt = SYSTEM_PROMPT

    def _build_messages(self, detail: OpinionResultCacheDB) -> list[dict]:
        return [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": (
                    f"舆情缓存ID：{detail.id}\n"
                    f"企业名称：{detail.company_name}\n"
                    f"统一社会信用代码：{detail.company_credit_code}\n"
                    f"数据归属：{detail.data_owner}\n"
                    f"关键词数据分类：{detail.data_category or ''}\n"
                    f"搜索内容：\n{detail.content}"
                ),
            },
        ]

    async def _analyze(self, detail: OpinionResultCacheDB) -> tuple[str, str | None]:
        config = model_config
        tool_registry = build_opinion_cache_tools()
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

    async def analyze(self, id: int) -> OpinionCacheResult:
        """根据舆情缓存ID读取内容、AI筛选，并标记为已处理"""
        lock = _detail_locks.get(id)
        if lock is None:
            lock = asyncio.Lock()
            _detail_locks[id] = lock
        if lock.locked():
            raise ValueError("该舆情正在分析中，请勿重复操作")
        await lock.acquire()
        try:
            async with _analysis_semaphore:
                # 读事务用完即释放，外部模型调用不占用数据库连接
                async with open_db_session() as db:
                    detail = await OpinionCacheService().get_detail(db, id)
                if not detail:
                    raise ValueError("舆情不存在")
                if detail.process_status != CacheProcessStatus.UNPROCESSED:
                    return OpinionCacheResult(
                        id=id,
                        processed=False,
                        process_status=detail.process_status,
                    )
                if not detail.content:
                    raise ValueError("舆情缺少内容，无法分析")

                analysis_result, content_summary = await self._analyze(detail)

                async with open_db_transaction() as tx:
                    process_status = (
                        await OpinionCacheService().post_ai_analyze_processed(
                            tx, id, analysis_result
                        )
                    )
                return OpinionCacheResult(
                    id=id,
                    processed=True,
                    process_status=process_status,
                    analysis_result=analysis_result,
                    content_summary=content_summary,
                )
        finally:
            lock.release()
            if _detail_locks.get(id) is lock:
                _detail_locks.pop(id, None)


register_analyzer(
    PostAnalyzerDefinition(
        key="zzycnjc_cache_post_analyzer",
        name="产能舆情缓存筛选器",
        analyzer_cls=ZzycnjcCacheResultPostAnalyzer,
    )
)
