from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class PostAnalyzerOption(BaseModel):
    """已注册的后置 AI 筛选器选项"""

    key: str = Field(description="筛选器标识")
    name: str = Field(description="筛选器名称")
    prompt: str = Field(description="筛选器系统提示词")


class DataOwnerPostAnalyzer(BaseModel):
    """数据归属与后置 AI 筛选器关联配置"""

    id: int = Field(description="配置主键")
    data_owner: str = Field(description="数据归属")
    data_owner_name: str = Field(description="数据归属名称")
    analyzer_key: str = Field(description="筛选器标识")
    analyzer_name: str = Field(description="筛选器名称")
    analyzer_prompt: str = Field(description="筛选器系统提示词")


class DataOwnerPostAnalyzerDB(BaseDB):
    __tablename__ = "data_owner_post_analyzer"
    id: Mapped[int] = mapped_column(primary_key=True)
    data_owner: Mapped[str] = mapped_column(unique=True)
    analyzer_key: Mapped[str]
