from typing import Annotated

from fastapi import Depends

from backend.app.company.company_service import CompanyService


def get_company_serv() -> CompanyService:
    return CompanyService()


DependsCompanyService = Annotated[CompanyService, Depends(get_company_serv)]
