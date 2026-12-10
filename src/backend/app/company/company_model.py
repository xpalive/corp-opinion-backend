from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class Company(BaseModel):
    """企业信息"""

    id: int = Field(description="企业主键")
    company_name: str = Field(description="企业名称")
    company_credit_code: str = Field(description="企业统一社会信用代码")
    priority: int = Field(default=0, description="优先级")
    data_owner: str = Field(description="数据归属")


class CompanyDB(BaseDB):
    __tablename__ = "company"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_name: Mapped[str]
    company_credit_code: Mapped[str]
    priority: Mapped[int] = mapped_column(default=0)
    data_owner: Mapped[str]
