from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class AiProvider(BaseModel):
    """AI搜索供应商"""

    id: int = Field(description="供应商主键")
    ai_key: str = Field(description="供应商英文标识")
    ai_name: str = Field(description="供应商名称")
    icon: str = Field(description="图标")
    config_template: str = Field(description="配置项模版说明")
    config: str = Field(description="配置项")
    enabled: bool = Field(description="是否启用")
    sort: int = Field(description="排序")


class AiProviderDB(BaseDB):
    __tablename__ = "ai_provider"
    id: Mapped[int] = mapped_column(primary_key=True)
    ai_key: Mapped[str] = mapped_column(unique=True)
    ai_name: Mapped[str] = mapped_column(unique=True)
    icon: Mapped[str] = mapped_column(default="")
    config: Mapped[str] = mapped_column(default="{}")
    enabled: Mapped[bool] = mapped_column(default=True)
    sort: Mapped[int] = mapped_column(default=0)
