from typing import Literal

from pydantic import BaseModel, Field


class TagParam(BaseModel):
    """大标签参数"""

    name: str = Field(description="标签名称")
    data_category: str = Field(description="数据分类")


class SubTagParam(TagParam):
    """小标签参数"""

    tag_id: int = Field(description="所属大标签主键")


class TagMoveParam(BaseModel):
    """标签排序参数"""

    kind: Literal["tag", "sub"] = Field(description="标签级别：tag 大标签，sub 小标签")
    id: int = Field(description="标签主键")
    direction: Literal["up", "down"] = Field(description="移动方向")
