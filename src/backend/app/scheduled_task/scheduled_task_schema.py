from pydantic import BaseModel, Field


class ScheduledTaskParam(BaseModel):
    """定时任务参数"""

    name: str = Field(description="任务名称")
    task_type: str = Field(description="任务类型")
    cron_expression: str = Field(description="Cron表达式")
    cron_description: str = Field(description="表达式说明")
    config: dict = Field(description="任务配置")
    enabled: bool = Field(default=True, description="是否启用")
