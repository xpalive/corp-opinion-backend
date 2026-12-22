from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import get_provider_registry
from backend.app.company.company_repository import CompanyRepository
from backend.app.opinion.opinion_detail_tag_repository import (
    OpinionDetailTagRepository,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_service import CompanyOpinionService
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.tag.tag_repository import TagRepository
from backend.database.db import get_db, get_db_transaction


async def get_company_opinion_serv(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> CompanyOpinionService:
    return CompanyOpinionService(
        session=db,
        company_rep=CompanyRepository(db=db, dbtrans=dbtrans),
        provider_rep=AiProviderRepository(db=db, dbtrans=dbtrans),
        prompt_rep=PromptRepository(db=db, dbtrans=dbtrans),
        opinion_rep=CompanyOpinionRepository(),
        tag_rep=TagRepository(db=db, dbtrans=dbtrans),
        detail_tag_rep=OpinionDetailTagRepository(),
        persist_repos={
            definition.key: definition.persist_repo_cls(dbtrans=dbtrans)
            for definition in get_provider_registry().values()
        },
    )


DependsCompanyOpinionService = Annotated[
    CompanyOpinionService, Depends(get_company_opinion_serv)
]
