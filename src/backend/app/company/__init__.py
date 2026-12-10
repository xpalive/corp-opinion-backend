from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncSession,
)

from backend.app.company.company_repository import CompanyRepository
from backend.app.company.company_service import CompanyService
from backend.database.db import get_db, get_db_transaction


async def get_company_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> CompanyRepository:
    return CompanyRepository(db=db, dbtrans=dbtrans)


async def get_company_serv(
    rep: Annotated[CompanyRepository, Depends(get_company_repo)],
) -> CompanyService:
    return CompanyService(rep)


DependsCompanyService = Annotated[CompanyService, Depends(get_company_serv)]
DependsCompanyRepository = Annotated[CompanyRepository, Depends(get_company_repo)]