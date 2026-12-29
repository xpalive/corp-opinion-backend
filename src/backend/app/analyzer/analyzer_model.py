from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class AnalyzerOption(BaseModel):
    """已注册的分析器选项"""

    key: str = Field(description="分析器标识")
    name: str = Field(description="分析器名称")
    prompt: str = Field(description="分析器系统提示词")


class DataOwnerAnalyzer(BaseModel):
    """数据归属与分析器关联配置"""

    id: int = Field(description="配置主键")
    data_owner: str = Field(description="数据归属")
    data_owner_name: str = Field(description="数据归属名称")
    analyzer_key: str = Field(description="分析器标识")
    analyzer_name: str = Field(description="分析器名称")
    analyzer_prompt: str = Field(description="分析器系统提示词")


class DataOwnerAnalyzerDB(BaseDB):
    __tablename__ = "data_owner_analyzer"
    id: Mapped[int] = mapped_column(primary_key=True)
    data_owner: Mapped[str] = mapped_column(unique=True)
    analyzer_key: Mapped[str]
