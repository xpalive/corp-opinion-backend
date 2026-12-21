from pydantic import BaseModel, Field


class OpinionQueryParam(BaseModel):
    """企业舆情分页查询参数"""

    data_owner: str = Field(description="数据归属")
    ai_provider: str = Field(description="AI搜索供应商")


class OpinionDetailParam(BaseModel):
    """企业舆情结果详情查询参数"""

    result_id: int = Field(description="结果主键")
    ai_provider: str = Field(description="AI搜索供应商")


class OpinionSearchParam(BaseModel):
    """触发搜索参数"""

    company_id: int = Field(description="企业主键")
    provider_id: int = Field(description="供应商主键")
    prompt_id: int | None = Field(default=None, description="提示词主键，不传时直接使用企业名称搜索")
    keyword: str | None = Field(default=None, description="关键词选项（数据分类），由后端转换为下属二级标签名称后代入提示词")
    next_update_days: int = Field(default=7, description="下次更新时间距今天数")
    force: bool = Field(default=False, description="是否强制搜索，忽略下次更新时间")
