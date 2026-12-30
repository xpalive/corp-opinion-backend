from backend.app.agent.ds_agent.tools import FunctionToolRegistry
from backend.app.opinion.opinion_cache_service import OpinionCacheService
from backend.app.tag.tag_service import TagService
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
    
    @registry.tool(
            name="query_tags_by_category",
            description="根据关键词数据分类(data_category)查询对应的一级、二级标签列表",
        )
    async def query_tags_by_category(data_category: str) -> dict:
        async with open_db_transaction() as db:
            return await TagService().get_tag_list_by_category(db, data_category)

    return registry
