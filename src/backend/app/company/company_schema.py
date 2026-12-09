
from datetime import datetime

from pydantic import Field

from backend.common.schema import SchemaBase


class CompanyQueryParam(SchemaBase):
    """用户查询参数"""

    companyName: str | None = Field(None, description='企业名称')
    status: str | None = Field(None, description='状态')
    cacheAtStart: datetime | None =Field(None,description='缓存时间开始')
    cacheAtEnd: datetime | None =Field(None,description='缓存时间结束')