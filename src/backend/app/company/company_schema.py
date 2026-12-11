from datetime import datetime

from pydantic import BaseModel, Field


class CompanyQueryParam(BaseModel):
    """用户查询参数"""

    company_name: str | None = Field(None, description="企业名称")
    status: str | None = Field(None, description="状态")
    cache_at_start: datetime | None = Field(None, description="缓存时间开始")
    cache_at_end: datetime | None = Field(None, description="缓存时间结束")
    data_owner: str | None = Field(None, description="数据归属")
