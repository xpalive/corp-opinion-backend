from typing import Literal

from pydantic import BaseModel, Field


class PromptParam(BaseModel):
    """提示词参数"""

    name: str = Field(description="提示词名称")
    content: str = Field(description="提示词内容")
    prompt_type: str = Field(description="提示词类型")
    data_owner: str | None = Field(default=None, description="数据归属")


class PromptMoveParam(BaseModel):
    """提示词排序参数"""

    id: int = Field(description="提示词主键")
    direction: Literal["up", "down"] = Field(description="移动方向")
