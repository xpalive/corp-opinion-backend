from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class DataOwner(BaseModel):
    """数据归属"""

    id: int = Field(description="数据归属主键")
    code: str = Field(description="数据标签")
    name: str = Field(description="数据标签名称")
    sort: int = Field(default=0, description="排序")


class DataOwnerDB(BaseDB):
    __tablename__ = "data_owner"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str]
    name: Mapped[str]
    sort: Mapped[int] = mapped_column(default=0)
