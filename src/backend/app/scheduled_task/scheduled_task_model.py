from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class TaskTypeOption(BaseModel):
    """任务类型选项"""

    key: str = Field(description="任务类型英文标识")
    name: str = Field(description="任务类型中文名称")


class ScheduledTask(BaseModel):
    """定时任务"""

    id: int = Field(description="任务主键")
    name: str = Field(description="任务名称")
    task_type: str = Field(description="任务类型")
    task_type_name: str = Field(description="任务类型名称")
    cron_expression: str = Field(description="Cron表达式")
    cron_description: str = Field(description="表达式说明")
    config: dict = Field(description="任务配置")
    enabled: bool = Field(description="是否启用")


class ScheduledTaskDB(BaseDB):
    __tablename__ = "scheduled_task"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    task_type: Mapped[str]
    cron_expression: Mapped[str]
    cron_description: Mapped[str]
    config: Mapped[str]
    enabled: Mapped[bool] = mapped_column(default=True)
