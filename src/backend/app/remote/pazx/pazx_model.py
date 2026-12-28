from decimal import Decimal
from typing import Generic, TypeVar

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

T = TypeVar("T")


class PazxCompanyBase(BaseModel):
    """平安征信企业基本信息"""

    model_config = ConfigDict(populate_by_name=True)

    id: int | None = None
    credit_no: str | None = Field(default=None, alias="creditNo")
    company_name: str | None = Field(default=None, alias="companyName")
    company_address: str | None = Field(default=None, alias="companyAddress")
    legal_person: str | None = Field(default=None, alias="legalPerson")
    normal_company_status: str | None = Field(
        default=None,
        validation_alias=AliasChoices("normalCompanyStatus", "nCompanyStatus"),
    )
    business_scope: str | None = Field(default=None, alias="businessScope")
    capital_num: Decimal | None = Field(default=None, alias="capitalNum")
    currency: str | None = None
    establish_date: int | None = Field(default=None, alias="establishDate")


class PazxIcBase(BaseModel):
    """平安征信 icBase 返回数据"""

    model_config = ConfigDict(populate_by_name=True)

    ods_pazx_opt_company_base: PazxCompanyBase | None = Field(
        default=None, alias="odsPazxOptCompanyBase"
    )


class PazxResult(BaseModel, Generic[T]):
    """平安征信接口统一返回"""

    data: T | None = None
    code: int | None = None
    message: str | None = None
