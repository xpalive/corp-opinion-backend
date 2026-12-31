from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from backend.app.opinion.opinion_model import ProcessStatus


class OpinionQueryParam(BaseModel):
    """企业舆情分页查询参数"""

    data_owner: str = Field(description="数据归属")
    ai_provider: str = Field(description="AI搜索供应商")
    company_name: str | None = Field(default=None, description="企业名称（模糊搜索）")
    company_credit_code: str | None = Field(default=None, description="统一信用代码（精准搜索）")
    search_time_start: date | None = Field(default=None, description="搜索时间开始")
    search_time_end: date | None = Field(default=None, description="搜索时间结束")


class OpinionDetailQueryParam(OpinionQueryParam):
    """企业舆情详情分页查询参数"""

    process_status: list[int] | None = Field(
        default=None,
        description="处理状态筛选，可传多个：0未处理、1AI处理、2人员处理、3已导出",
    )
    has_tag: bool | None = Field(
        default=None,
        description="是否有标签：true 标签数大于0，false 标签数等于0",
    )
    analysis_time_start: date | None = Field(default=None, description="AI分析时间开始")
    analysis_time_end: date | None = Field(default=None, description="AI分析时间结束")
    analysis_time_sort: Literal["asc", "desc"] | None = Field(
        default=None, description="AI分析时间排序：asc升序、desc降序"
    )


class OpinionDetailParam(BaseModel):
    """企业舆情结果详情查询参数"""

    result_id: int = Field(description="结果主键")


class OpinionDetailTagParam(BaseModel):
    """企业舆情详情打标签参数"""

    data_category: str = Field(description="关键词数据分类")
    tag_id: int = Field(description="一级标签主键")
    sub_tag_id: int = Field(description="二级标签主键")


class OpinionDetailStatusParam(BaseModel):
    """企业舆情详情处理状态修改参数（支持单条和批量）"""

    ids: list[int] = Field(min_length=1, description="详情主键列表")
    process_status: int = Field(
        ge=ProcessStatus.UNPROCESSED,
        le=ProcessStatus.EXPORTED,
        description="处理状态：0未处理、1AI处理、2人员处理、3已导出",
    )


class OpinionDetailDeleteParam(BaseModel):
    """企业舆情详情批量删除参数"""

    ids: list[int] = Field(min_length=1, description="详情主键列表")


class OpinionAnalyzeParam(BaseModel):
    """企业舆情详情 AI 分析参数"""

    model: str | None = Field(default=None, description="模型名称，不传使用默认模型")


class OpinionSearchParam(BaseModel):
    """触发搜索参数"""

    company_id: int = Field(description="企业主键")
    provider_id: int = Field(description="供应商主键")
    prompt_id: int | None = Field(default=None, description="提示词主键，不传时直接使用企业名称搜索")
    data_category: str | None = Field(default=None, description="关键词数据分类，由后端转换为下属二级标签名称后代入提示词")
    next_update_days: int = Field(default=7, description="下次更新时间距今天数")
    force: bool = Field(default=False, description="是否强制搜索，忽略下次更新时间")
