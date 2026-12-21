from datetime import date

from pydantic import BaseModel, Field
from sqlalchemy import Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class OpinionCard(BaseModel):
    """企业舆情分页卡片"""

    id: int = Field(description="结果主键")
    company_id: int = Field(description="企业主键")
    company_name: str = Field(description="企业名称")
    company_credit_code: str = Field(description="企业统一社会信用代码")
    data_owner: str = Field(description="数据归属")
    ai_provider: str = Field(description="AI搜索供应商")
    search_time: date = Field(description="搜索时间")
    next_update_time: date = Field(description="下次更新时间")


class OpinionReference(BaseModel):
    """结果详情"""

    id: int = Field(description="结果详情主键")
    content: str | None = Field(default=None, description="内容")
    date: str | None = Field(default=None, description="时间")
    icon: str | None = Field(default=None, description="图标")
    image: str | None = Field(default=None, description="图片")
    title: str | None = Field(default=None, description="标题")
    type: str | None = Field(default=None, description="类型")
    url: str = Field(description="链接")
    video: str | None = Field(default=None, description="视频")
    web_anchor: str | None = Field(default=None, description="网页锚点")
    website: str | None = Field(default=None, description="网站")
    tag_count: int = Field(default=0, description="已打标签数量")


class OpinionResultDetail(OpinionCard):
    """企业舆情结果详情"""

    content: str = Field(description="返回内容")
    finish_reason: str = Field(description="结束原因")
    usage: str = Field(description="token使用情况")
    keyword: str | None = Field(default=None, description="搜索时选择的关键词选项")
    prompt_id: int | None = Field(default=None, description="搜索时使用的提示词主键")
    prompt: str | None = Field(
        default=None, description="搜索时使用的提示词内容（按企业名称、关键词、提示词还原）"
    )
    references: list[OpinionReference] = Field(default_factory=list, description="结果详情列表")


class QianfanResultDB(BaseDB):
    __tablename__ = "qianfan_result"
    __table_args__ = (
        UniqueConstraint(
            "company_credit_code", "data_owner", name="uq_qianfan_result_company_owner"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int]
    company_name: Mapped[str]
    company_credit_code: Mapped[str]
    content: Mapped[str]
    finish_reason: Mapped[str]
    usage: Mapped[str]
    data_owner: Mapped[str]
    ai_provider: Mapped[str]
    search_time: Mapped[date]
    next_update_time: Mapped[date]
    keyword: Mapped[str | None] = mapped_column(nullable=True)
    prompt_id: Mapped[int | None] = mapped_column(nullable=True)


class QianfanResultDetailDB(BaseDB):
    __tablename__ = "qianfan_result_detail"
    __table_args__ = (
        UniqueConstraint(
            "company_credit_code",
            "data_owner",
            "url",
            name="uq_qianfan_detail_company_owner_url",
        ),
        Index("idx_qianfan_result_detail_url", "url"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_credit_code: Mapped[str]
    data_owner: Mapped[str]
    content: Mapped[str | None] = mapped_column(nullable=True)
    date: Mapped[str | None] = mapped_column(nullable=True)
    icon: Mapped[str | None] = mapped_column(nullable=True)
    image: Mapped[str | None] = mapped_column(nullable=True)
    title: Mapped[str | None] = mapped_column(nullable=True)
    type: Mapped[str | None] = mapped_column(nullable=True)
    url: Mapped[str]
    video: Mapped[str | None] = mapped_column(nullable=True)
    web_anchor: Mapped[str | None] = mapped_column(nullable=True)
    website: Mapped[str | None] = mapped_column(nullable=True)
    tag_count: Mapped[int] = mapped_column(default=0)


class DeepSeekResultDB(BaseDB):
    __tablename__ = "deepseek_result"
    __table_args__ = (
        UniqueConstraint(
            "company_credit_code", "data_owner", name="uq_deepseek_result_company_owner"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int]
    company_name: Mapped[str]
    company_credit_code: Mapped[str]
    content: Mapped[str]
    finish_reason: Mapped[str]
    usage: Mapped[str]
    data_owner: Mapped[str]
    ai_provider: Mapped[str]
    search_time: Mapped[date]
    next_update_time: Mapped[date]
    keyword: Mapped[str | None] = mapped_column(nullable=True)
    prompt_id: Mapped[int | None] = mapped_column(nullable=True)


class DeepSeekResultDetailDB(BaseDB):
    __tablename__ = "deepseek_result_detail"
    __table_args__ = (
        UniqueConstraint(
            "company_credit_code",
            "data_owner",
            "url",
            name="uq_deepseek_detail_company_owner_url",
        ),
        Index("idx_deepseek_result_detail_url", "url"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_credit_code: Mapped[str]
    data_owner: Mapped[str]
    type: Mapped[str | None] = mapped_column(nullable=True)
    url: Mapped[str]
    title: Mapped[str | None] = mapped_column(nullable=True)
    content: Mapped[str | None] = mapped_column(nullable=True)
    tag_count: Mapped[int] = mapped_column(default=0)
