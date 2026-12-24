from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import get_provider_registry
from backend.app.company.company_repository import CompanyRepository
from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.opinion.opinion_detail_tag_repository import (
    OpinionDetailTagRepository,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_service import CompanyOpinionService
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.tag.tag_repository import TagRepository
from backend.database.db import get_db, get_db_transaction


def create_company_opinion_service(
    db: AsyncSession, dbtrans: AsyncSession
) -> CompanyOpinionService:
    """构造企业舆情 Service，供接口依赖注入和定时任务等场景复用"""
    return CompanyOpinionService(
        db=db,
        dbtrans=dbtrans,
        company_rep=CompanyRepository(db=db, dbtrans=dbtrans),
        provider_rep=AiProviderRepository(db=db, dbtrans=dbtrans),
        prompt_rep=PromptRepository(db=db, dbtrans=dbtrans),
        opinion_rep=CompanyOpinionRepository(),
        tag_rep=TagRepository(db=db, dbtrans=dbtrans),
        detail_tag_rep=OpinionDetailTagRepository(),
        data_owner_rep=DataOwnerRepository(db=db, dbtrans=dbtrans),
        persist_repos={
            definition.key: definition.persist_repo_cls(dbtrans=dbtrans)
            for definition in get_provider_registry().values()
        },
    )


async def get_company_opinion_serv(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> CompanyOpinionService:
    return create_company_opinion_service(db, dbtrans)


DependsCompanyOpinionService = Annotated[
    CompanyOpinionService, Depends(get_company_opinion_serv)
]
