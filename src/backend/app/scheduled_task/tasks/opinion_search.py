from pydantic import BaseModel, Field

from backend.app.scheduled_task.tasks.registry import TaskDefinition, register_task


class OpinionSearchTaskConfig(BaseModel):
    """企业舆情搜索任务配置"""

    data_owner: str = Field(description="数据归属")
    provider_id: int = Field(description="AI搜索供应商主键")
    data_category: str = Field(description="关键词（数据分类）")
    prompt_id: int = Field(description="提示词主键")


register_task(
    TaskDefinition(
        key="opinion_search",
        name="企业舆情搜索",
        config_model=OpinionSearchTaskConfig,
    )
)
