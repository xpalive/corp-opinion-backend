from pydantic import BaseModel, Field


class CompanyQueryParam(BaseModel):
    """用户查询参数"""

    company_name: str | None = Field(None, description="企业名称")
    data_owner: str | None = Field(None, description="数据归属")


class CompanyParam(BaseModel):
    """新增/修改企业参数"""

    company_name: str = Field(description="企业名称")
    company_credit_code: str = Field(description="企业统一社会信用代码")
    priority: int = Field(default=0, description="优先级")
    data_owner: str = Field(description="数据归属")


class CompanyBatchDeleteParam(BaseModel):
    """批量删除企业参数"""

    ids: list[int] = Field(description="企业主键列表")


class CompanyNameUpdateParam(BaseModel):
    """根据统一社会信用代码更新企业名称参数"""

    company_credit_code: str = Field(description="企业统一社会信用代码")
    company_name: str = Field(description="企业名称")
