from backend.app.agent.ds_agent.tools import FunctionToolRegistry
from backend.app.opinion.opinion_detail_tag_service import OpinionDetailTagService
from backend.app.opinion.opinion_model import OpinionDetailTag, ProcessStatus
from backend.app.opinion.opinion_schema import OpinionDetailTagParam
from backend.app.tag.tag_service import TagService
from backend.database.db import open_db_transaction


def build_opinion_tools() -> FunctionToolRegistry:
    """构建企业舆情智能体可用的本地 function call 工具"""
    registry = FunctionToolRegistry()

    @registry.tool(
        name="query_tags_by_category",
        description="根据关键词数据分类(data_category)查询对应的一级、二级标签列表",
    )
    async def query_tags_by_category(data_category: str) -> dict:
        async with open_db_transaction() as db:
            return await TagService().get_tag_list_by_category(db, data_category)

    @registry.tool(
        name="add_opinion_tag",
        description="为指定的企业舆情详情(opinion_result_detail)打一个标签",
    )
    async def add_opinion_tag(
        detail_id: int,
        tag_id: int,
        sub_tag_id: int,
        data_category: str,
    ) -> dict:
        async with open_db_transaction() as db:
            record: OpinionDetailTag = await OpinionDetailTagService().add_detail_tag(
                db,
                detail_id,
                OpinionDetailTagParam(
                    data_category=data_category,
                    tag_id=tag_id,
                    sub_tag_id=sub_tag_id,
                ),
                process_status=ProcessStatus.AI_PROCESSED,
            )
        return {
            "success": True,
            "id": record.id,
            "detail_id": record.detail_id,
            "tag_id": record.tag_id,
            "tag_name": record.tag_name,
            "sub_tag_id": record.sub_tag_id,
            "sub_tag_name": record.sub_tag_name,
        }

    return registry
