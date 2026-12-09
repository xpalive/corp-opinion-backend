from datetime import datetime

from pydantic import BaseModel, Field


class Company(BaseModel):
    """企业信息"""

    id: int = Field(description="企业主键")
    company_name: str = Field(description="企业名称")
    company_credit_code: str = Field(description="企业统一社会信用代码")
    cache_at: datetime | None = Field(default=None, description="企业缓存时间")
    company_summary: str | None = Field(default=None, description="企业舆情总结")
    data_src: str = Field(description="数据来源")
