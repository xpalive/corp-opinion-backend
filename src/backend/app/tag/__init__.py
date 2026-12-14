from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.tag.tag_repository import TagRepository
from backend.app.tag.tag_service import TagService
from backend.database.db import get_db, get_db_transaction


async def get_tag_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> TagRepository:
    return TagRepository(db=db, dbtrans=dbtrans)


async def get_tag_serv(
    rep: Annotated[TagRepository, Depends(get_tag_repo)],
) -> TagService:
    return TagService(rep)


DependsTagService = Annotated[TagService, Depends(get_tag_serv)]
DependsTagRepository = Annotated[TagRepository, Depends(get_tag_repo)]
