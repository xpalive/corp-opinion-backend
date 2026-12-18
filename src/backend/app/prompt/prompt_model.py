from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class Prompt(BaseModel):
    """提示词"""

    id: int = Field(description="提示词主键")
    name: str = Field(description="提示词名称")
    content: str = Field(description="提示词内容")
    prompt_type: str = Field(description="提示词类型")
    data_owner: str | None = Field(default=None, description="数据归属")
    sort: int = Field(description="排序")


class PromptDB(BaseDB):
    __tablename__ = "prompt"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    content: Mapped[str]
    prompt_type: Mapped[str]
    data_owner: Mapped[str | None] = mapped_column(nullable=True)
    sort: Mapped[int] = mapped_column(default=0)
