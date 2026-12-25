from typing import Literal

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
    runtime_status: Literal["stopped", "waiting", "running"] = Field(
        default="stopped", description="运行状态"
    )
    next_run_time: str | None = Field(default=None, description="下次执行时间")


class FailedCompany(BaseModel):
    """执行失败的企业"""

    company_name: str = Field(description="企业名称")
    reason: str = Field(description="失败原因")


class TaskExecutionInfo(BaseModel):
    """任务执行所需的配置信息"""

    id: int = Field(description="任务主键")
    task_type: str = Field(description="任务类型")
    config: str = Field(description="任务配置 JSON")
    enabled: bool = Field(description="是否启用")


class TaskRuntime(BaseModel):
    """任务运行快照"""

    task_id: int = Field(description="任务主键")
    status: Literal["stopped", "waiting", "running"] = Field(
        default="stopped", description="运行状态"
    )
    next_run_time: str | None = Field(default=None, description="下次执行时间")
    total: int = Field(default=0, description="本轮企业总数")
    current_index: int = Field(default=0, description="当前执行到第几个企业")
    current_company: str = Field(default="", description="当前企业名称")
    model_name: str = Field(default="", description="大模型名称")
    prompt: str = Field(default="", description="当前提示词内容")
    current_start_time: str | None = Field(default=None, description="当前企业开始执行时间")
    round_start_time: str | None = Field(default=None, description="本轮开始时间")
    round_end_time: str | None = Field(default=None, description="本轮结束时间")
    success_count: int = Field(default=0, description="成功数量")
    fail_count: int = Field(default=0, description="失败数量")
    failed_companies: list[FailedCompany] = Field(
        default_factory=list, description="失败企业列表"
    )
    skipped_at: str | None = Field(default=None, description="最近一次跳过的触发时间")
    error: str | None = Field(default=None, description="本轮错误信息")


class ScheduledTaskDB(BaseDB):
    __tablename__ = "scheduled_task"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    task_type: Mapped[str]
    cron_expression: Mapped[str]
    cron_description: Mapped[str]
    config: Mapped[str]
    enabled: Mapped[bool] = mapped_column(default=True)
