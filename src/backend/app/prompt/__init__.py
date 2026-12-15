from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.prompt.prompt_service import PromptService
from backend.database.db import get_db, get_db_transaction


async def get_prompt_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> PromptRepository:
    return PromptRepository(db=db, dbtrans=dbtrans)


async def get_prompt_serv(
    rep: Annotated[PromptRepository, Depends(get_prompt_repo)],
) -> PromptService:
    return PromptService(rep)


DependsPromptService = Annotated[PromptService, Depends(get_prompt_serv)]
DependsPromptRepository = Annotated[PromptRepository, Depends(get_prompt_repo)]
