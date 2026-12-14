from pydantic import BaseModel, Field


class DataOwnerParam(BaseModel):
    """数据归属参数"""

    code: str = Field(description="数据标签")
    name: str = Field(description="数据标签名称")
    sort: int = Field(default=0, description="排序")
