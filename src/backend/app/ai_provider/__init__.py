from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.ai_provider_service import AiProviderService
from backend.database.db import get_db, get_db_transaction


async def get_ai_provider_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> AiProviderRepository:
    return AiProviderRepository(db=db, dbtrans=dbtrans)


async def get_ai_provider_serv(
    rep: Annotated[AiProviderRepository, Depends(get_ai_provider_repo)],
) -> AiProviderService:
    return AiProviderService(rep)


DependsAiProviderService = Annotated[AiProviderService, Depends(get_ai_provider_serv)]
DependsAiProviderRepository = Annotated[
    AiProviderRepository, Depends(get_ai_provider_repo)
]
