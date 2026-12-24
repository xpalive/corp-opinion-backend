import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.ds_agent.client import DeepSeekAgentClient
from backend.app.agent.ds_agent.prompts import OPINION_ANALYZER_SYSTEM_PROMPT
from backend.app.agent.tools import build_opinion_tools
from backend.app.opinion import create_company_opinion_service
from backend.app.opinion.opinion_repository import CompanyOpinionRepository

# DeepSeek 模型内置的网页读取能力，需要配置在请求的 tools 中
DEEPSEEK_READ_URL_TOOL = {"type": "deepseek_read_url", "name": "deepseek_read_url"}

# AI 分析最大并发数
MAX_CONCURRENT_ANALYSIS = 20
_analysis_semaphore = asyncio.Semaphore(MAX_CONCURRENT_ANALYSIS)
# 按详情ID加 advisory lock，防止同一详情重复分析
ANALYSIS_LOCK_BASE = 7_000_000_000


async def _try_lock_detail(dbtrans: AsyncSession, detail_id: int) -> int:
    lock_key = ANALYSIS_LOCK_BASE + detail_id
    acquired = (
        await dbtrans.execute(
            text("SELECT pg_try_advisory_lock(:key)"), {"key": lock_key}
        )
    ).scalar_one()
    if not acquired:
        raise ValueError("该详情正在分析中，请勿重复操作")
    return lock_key


async def _unlock_detail(dbtrans: AsyncSession, lock_key: int) -> None:
    await dbtrans.execute(
        text("SELECT pg_advisory_unlock(:key)"), {"key": lock_key}
    )


async def analyze_opinion_detail(
    db: AsyncSession,
    dbtrans: AsyncSession,
    detail_id: int,
    model: str | None = None,
) -> dict:
    """根据舆情详情ID读取网页内容、AI分析并自动打标签"""
    lock_key = await _try_lock_detail(dbtrans, detail_id)
    try:
        async with _analysis_semaphore:
            detail = await CompanyOpinionRepository().get_detail_analysis_info(
                dbtrans, detail_id
            )
            if not detail:
                raise ValueError("详情不存在")
            if detail["process_status"] != 0:
                return {
                    "detail_id": detail_id,
                    "processed": False,
                    "process_status": detail["process_status"],
                    "analysis_result": detail["analysis_result"],
                }
            if not detail["url"]:
                raise ValueError("详情缺少链接，无法分析")

            tool_registry = build_opinion_tools(db, dbtrans)
            messages = [
                {"role": "system", "content": OPINION_ANALYZER_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"舆情详情ID：{detail_id}\n"
                        f"企业名称：{detail['company_name']}\n"
                        f"统一信用代码：{detail['company_credit_code']}\n"
                        f"网页标题：{detail['title'] or ''}\n"
                        f"网页链接：{detail['url']}\n"
                        f"关键词数据分类：{detail['data_category'] or ''}"
                    ),
                },
            ]

            async with DeepSeekAgentClient(tools=tool_registry, model=model) as client:
                analysis_result = await client.chat(
                    messages,
                    tools=[DEEPSEEK_READ_URL_TOOL],
                )

            # 分析过程中智能体可能已调用打标签工具，导致 version/process_status 变化，
            # 回写前需重新读取最新版本；若已被人工确认（状态 2）则拒绝覆盖
            latest = await CompanyOpinionRepository().get_detail_analysis_info(
                dbtrans, detail_id
            )
            if not latest:
                raise ValueError("详情不存在")
            if latest["process_status"] == 2:
                raise ValueError("数据已被修改，请重试")
            serv = create_company_opinion_service(db, dbtrans)
            updated = await serv.update_detail_analysis_result(
                detail_id, latest["version"], analysis_result
            )
            if not updated:
                raise ValueError("数据已被修改，请重试")
            return {
                "detail_id": detail_id,
                "processed": True,
                "process_status": 1,
                "analysis_result": analysis_result,
            }
    finally:
        await _unlock_detail(dbtrans, lock_key)
