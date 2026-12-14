from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.data_owner.data_owner_service import DataOwnerService
from backend.database.db import get_db, get_db_transaction


async def get_data_owner_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> DataOwnerRepository:
    return DataOwnerRepository(db=db, dbtrans=dbtrans)


async def get_data_owner_serv(
    rep: Annotated[DataOwnerRepository, Depends(get_data_owner_repo)],
) -> DataOwnerService:
    return DataOwnerService(rep)


DependsDataOwnerService = Annotated[DataOwnerService, Depends(get_data_owner_serv)]
DependsDataOwnerRepository = Annotated[DataOwnerRepository, Depends(get_data_owner_repo)]
