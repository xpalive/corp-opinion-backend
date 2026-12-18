from typing import Literal

from pydantic import BaseModel, Field


class CronExpressionParam(BaseModel):
    """Cron表达式参数"""

    expression: str = Field(description="Cron表达式")
    description: str = Field(description="表达式说明")
    sort: int | None = Field(default=None, description="排序")


class CronExpressionMoveParam(BaseModel):
    """Cron表达式排序参数"""

    id: int = Field(description="Cron表达式主键")
    direction: Literal["up", "down"] = Field(description="移动方向")
