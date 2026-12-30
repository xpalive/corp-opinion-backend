from backend.app.agent.ds_agent.tools import FunctionToolRegistry
from backend.app.opinion.opinion_cache_service import OpinionCacheService
from backend.database.db import open_db_transaction


def build_opinion_cache_tools() -> FunctionToolRegistry:
    """构建企业舆情缓存智能体可用的本地 function call 工具"""
    registry = FunctionToolRegistry()

    @registry.tool(
        name="move_cache_to_result",
        description="根据缓存数据的id，将缓存数据迁移到结果表中",
    )
    async def move_cache_to_result(id: int) -> dict:
        async with open_db_transaction() as db:
            result_id = await OpinionCacheService().move_to_result(db, id)
        return {"success": True, "result_id": result_id}

    return registry
