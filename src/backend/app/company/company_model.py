from datetime import datetime

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class Company(BaseModel):
    """企业信息"""

    id: int = Field(description="企业主键")
    company_name: str = Field(description="企业名称")
    company_credit_code: str = Field(description="企业统一社会信用代码")
    priority: int = Field(default=0, description="优先级")
    data_owner: str = Field(description="数据归属")
    import_time: datetime = Field(description="导入时间")
    update_time: datetime = Field(description="更新时间")


class CompanyDB(BaseDB):
    __tablename__ = "company"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_name: Mapped[str]
    company_credit_code: Mapped[str]
    priority: Mapped[int] = mapped_column(default=0)
    data_owner: Mapped[str]
    import_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("NOW()")
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("NOW()")
    )


class CompanyNameUpdateResult(BaseModel):
    """远程更新企业名称结果"""

    updated: bool = Field(description="是否执行了更新")
    company_name: str = Field(description="当前企业名称")
    message: str = Field(description="提示信息")
