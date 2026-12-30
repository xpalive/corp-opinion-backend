from datetime import date, datetime

from pydantic import BaseModel, Field
from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class CacheProcessStatus:
    """企业舆情搜索缓存处理状态常量"""

    UNPROCESSED = 0  # 未处理
    PROCESSED_NOT_MIGRATED = 10  # 已处理未迁移
    PROCESSED_MIGRATED = 11  # 已处理已迁移


class OpinionResultCacheDB(BaseDB):
    """企业舆情结果缓存表"""

    __tablename__ = "opinion_result_cache"
    __table_args__ = (
        UniqueConstraint(
            "company_credit_code",
            "data_owner",
            "ai_provider",
            name="uq_opinion_result_cache_company_owner_provider",
        ),
        Index("idx_opinion_result_cache_owner_provider", "data_owner", "ai_provider"),
        Index("idx_opinion_result_cache_company", "company_id"),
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
    analysis_result: Mapped[str | None] = mapped_column(nullable=True)
    process_status: Mapped[int] = mapped_column(
        default=CacheProcessStatus.UNPROCESSED, server_default=text("0")
    )


class OpinionResultDetailCacheDB(BaseDB):
    """企业舆情结果详情缓存表"""

    __tablename__ = "opinion_result_detail_cache"
    __table_args__ = (
        UniqueConstraint(
            "result_id", "url", name="uq_opinion_detail_cache_result_url"
        ),
        Index("idx_opinion_result_detail_cache_url", "url"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    result_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("opinion_result_cache.id", ondelete="CASCADE")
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


class OpinionCacheResult(BaseModel):
    """企业舆情缓存 AI 筛选结果"""

    id: int = Field(description="舆情缓存主键")
    processed: bool = Field(description="是否完成 AI 筛选")
    process_status: int | None = Field(default=None, description="处理状态")
    analysis_result: str | None = Field(default=None, description="分析结果")
    content_summary: str | None = Field(default=None, description="内容总结")


class OpinionCacheStatus(BaseModel):
    """企业舆情缓存处理状态与 AI 筛选结果"""

    id: int = Field(description="舆情缓存主键")
    process_status: int = Field(description="处理状态")
    analysis_result: str | None = Field(default=None, description="分析结果")