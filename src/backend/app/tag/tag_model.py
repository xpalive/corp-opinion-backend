from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class SubTag(BaseModel):
    """小标签"""

    id: int = Field(description="小标签主键")
    tag_id: int = Field(description="所属大标签主键")
    name: str = Field(description="标签名称")
    data_category: str = Field(description="数据分类")
    sort: int = Field(default=0, description="排序")


class Tag(BaseModel):
    """大标签"""

    id: int = Field(description="大标签主键")
    name: str = Field(description="标签名称")
    data_category: str = Field(description="数据分类")
    sort: int = Field(default=0, description="排序")
    children: list[SubTag] = Field(default_factory=list, description="小标签列表")


class TagDB(BaseDB):
    __tablename__ = "tag"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    data_category: Mapped[str]
    sort: Mapped[int] = mapped_column(default=0)


class SubTagDB(BaseDB):
    __tablename__ = "sub_tag"
    id: Mapped[int] = mapped_column(primary_key=True)
    tag_id: Mapped[int] = mapped_column(ForeignKey("tag.id"))
    name: Mapped[str]
    data_category: Mapped[str]
    sort: Mapped[int] = mapped_column(default=0)
