from pydantic import BaseModel, Field


class PromptParam(BaseModel):
    """提示词参数"""

    name: str = Field(description="提示词名称")
    content: str = Field(description="提示词内容")
    prompt_type: str = Field(description="提示词类型")
    data_owner: str | None = Field(default=None, description="数据归属")
