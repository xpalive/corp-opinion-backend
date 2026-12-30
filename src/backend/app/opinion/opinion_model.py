from datetime import date, datetime

from pydantic import BaseModel, Field, field_serializer
from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


def _format_time(value: datetime | None) -> str | None:
    """时间统一格式化为 年月日时分秒（本地时区）"""
    if value is None:
        return None
    return value.astimezone().strftime("%Y-%m-%d %H:%M:%S")


class ProcessStatus:
    """企业舆情详情处理状态常量（与数据库数值一致，直接使用数字对比）"""

    UNPROCESSED = 0  # 未处理
    AI_PROCESSED = 1  # AI处理
    MANUAL_CONFIRMED = 2  # 人员处理
    EXPORTED = 3  # 已导出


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
    date: datetime | None = Field(default=None, description="时间")
    icon: str | None = Field(default=None, description="图标")
    image: str | None = Field(default=None, description="图片")
    title: str | None = Field(default=None, description="标题")
    type: str | None = Field(default=None, description="类型")
    url: str = Field(description="链接")
    video: str | None = Field(default=None, description="视频")
    web_anchor: str | None = Field(default=None, description="网页锚点")
    website: str | None = Field(default=None, description="网站")
    tag_count: int = Field(default=0, description="已打标签数量")
    analysis_result: str | None = Field(default=None, description="网页内容 AI 分析结果")
    create_time: datetime | None = Field(default=None, description="发现时间")
    analysis_time: datetime | None = Field(default=None, description="AI 分析时间")
    process_status: int = Field(
        default=0, description="处理状态：0未处理、1AI处理、2人员处理、3已导出"
    )

    @field_serializer("date", "create_time", "analysis_time")
    def _serialize_time(self, value: datetime | None) -> str | None:
        return _format_time(value)


class OpinionResultDetail(OpinionCard):
    """企业舆情结果详情"""

    content: str = Field(description="返回内容")
    finish_reason: str = Field(description="结束原因")
    usage: dict = Field(default_factory=dict, description="token使用情况")
    data_category: str | None = Field(default=None, description="搜索时选择的关键词数据分类")
    prompt_id: int | None = Field(default=None, description="搜索时使用的提示词主键")
    prompt: str | None = Field(
        default=None, description="搜索时使用的提示词内容（按企业名称、关键词、提示词还原）"
    )
    references: list[OpinionReference] = Field(default_factory=list, description="结果详情列表")


class OpinionDetailTag(BaseModel):
    """企业舆情详情已打标签"""

    id: int = Field(description="关联标签主键")
    detail_id: int = Field(description="详情主键")
    data_category: str = Field(description="关键词数据分类")
    tag_id: int = Field(description="一级标签主键")
    tag_name: str = Field(description="一级标签名称")
    sub_tag_id: int = Field(description="二级标签主键")
    sub_tag_name: str = Field(description="二级标签名称")


class OpinionDetailItem(BaseModel):
    """企业舆情详情列表项（结果表联表详情表）"""

    id: int = Field(description="详情主键")
    result_id: int = Field(description="结果主键")
    company_name: str = Field(description="企业名称")
    company_credit_code: str = Field(description="企业统一社会信用代码")
    data_owner: str = Field(description="数据归属")
    ai_provider: str = Field(description="AI搜索供应商")
    search_time: date = Field(description="搜索时间")
    next_update_time: date = Field(description="下次更新时间")
    data_category: str | None = Field(default=None, description="搜索时选择的关键词数据分类")
    prompt_id: int | None = Field(default=None, description="搜索时使用的提示词主键")
    url: str = Field(description="链接")
    title: str | None = Field(default=None, description="标题")
    content: str | None = Field(default=None, description="网页内容整理总结")
    tag_count: int = Field(default=0, description="已打标签数量")
    analysis_result: str | None = Field(default=None, description="网页内容 AI 分析结果")
    create_time: datetime | None = Field(default=None, description="发现时间")
    analysis_time: datetime | None = Field(default=None, description="AI 分析时间")
    process_status: int = Field(
        default=0, description="处理状态：0未处理、1AI处理过、2人员二次确认过、3已导出"
    )

    @field_serializer("create_time", "analysis_time")
    def _serialize_time(self, value: datetime | None) -> str | None:
        return _format_time(value)


class OpinionDetailStats(BaseModel):
    """企业舆情详情统计信息"""

    tagged_company_count: int = Field(description="标签数量不为0的企业数")
    tag_count: int = Field(description="共打标签的数量")


class OpinionAnalyzeResult(BaseModel):
    """企业舆情详情 AI 分析结果"""

    detail_id: int = Field(description="详情主键")
    processed: bool = Field(description="是否完成 AI 分析")
    process_status: int | None = Field(default=None, description="处理状态")
    analysis_result: str | None = Field(default=None, description="AI 分析结果")


class OpinionResultDB(BaseDB):
    """企业舆情结果表（所有供应商共用）"""

    __tablename__ = "opinion_result"
    __table_args__ = (
        UniqueConstraint(
            "company_credit_code",
            "data_owner",
            "ai_provider",
            name="uq_opinion_result_company_owner_provider",
        ),
        Index("idx_opinion_result_owner_provider", "data_owner", "ai_provider"),
        Index("idx_opinion_result_company", "company_id"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    company_id: Mapped[int] = mapped_column(BigInteger)
    company_name: Mapped[str]
    company_credit_code: Mapped[str]
    content: Mapped[str]
    finish_reason: Mapped[str]
    usage: Mapped[dict] = mapped_column(JSONB)
    data_owner: Mapped[str]
    ai_provider: Mapped[str]
    search_time: Mapped[date]
    next_update_time: Mapped[date]
    data_category: Mapped[str | None] = mapped_column(nullable=True)
    prompt_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class OpinionResultDetailDB(BaseDB):
    """企业舆情结果详情表（所有供应商共用，供应商个性化字段放可空列或 extra）"""

    __tablename__ = "opinion_result_detail"
    __table_args__ = (
        UniqueConstraint("result_id", "url", name="uq_opinion_detail_result_url"),
        Index("idx_opinion_result_detail_url", "url"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    result_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("opinion_result.id", ondelete="CASCADE")
    )
    url: Mapped[str]
    content: Mapped[str | None] = mapped_column(nullable=True)
    date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    icon: Mapped[str | None] = mapped_column(nullable=True)
    image: Mapped[str | None] = mapped_column(nullable=True)
    title: Mapped[str | None] = mapped_column(nullable=True)
    type: Mapped[str | None] = mapped_column(nullable=True)
    video: Mapped[str | None] = mapped_column(nullable=True)
    web_anchor: Mapped[str | None] = mapped_column(nullable=True)
    website: Mapped[str | None] = mapped_column(nullable=True)
    tag_count: Mapped[int] = mapped_column(default=0)
    extra: Mapped[dict] = mapped_column(
        JSONB, default=dict, server_default=text("'{}'::jsonb")
    )
    analysis_result: Mapped[str | None] = mapped_column(nullable=True)
    create_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("NOW()")
    )
    analysis_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    process_status: Mapped[int] = mapped_column(
        default=0, server_default=text("0")
    )
    version: Mapped[int] = mapped_column(default=0, server_default=text("0"))


class OpinionResultDetailTagDB(BaseDB):
    """企业舆情结果详情标签关联表"""

    __tablename__ = "opinion_result_detail_tag"
    __table_args__ = (
        UniqueConstraint("detail_id", "sub_tag_id", name="uq_opinion_detail_tag_detail_sub"),
        Index("idx_opinion_detail_tag_detail", "detail_id"),
        Index("idx_opinion_detail_tag_sub", "sub_tag_id"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    detail_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("opinion_result_detail.id", ondelete="CASCADE")
    )
    data_category: Mapped[str]
    tag_id: Mapped[int]
    tag_name: Mapped[str]
    sub_tag_id: Mapped[int]
    sub_tag_name: Mapped[str]
