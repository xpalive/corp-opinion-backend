from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.search.base_repository import BasePersistRepository
from backend.app.ai_provider.search.deepseek_repository import DeepSeekPersistRepository
from backend.app.ai_provider.search.qianfan_repository import QianfanPersistRepository
from backend.app.company.company_repository import CompanyRepository
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_service import CompanyOpinionService
from backend.app.prompt.prompt_repository import PromptRepository
from backend.database.db import get_db, get_db_transaction

PERSIST_REPOSITORIES: dict[str, type[BasePersistRepository]] = {
    "百度千帆": QianfanPersistRepository,
    "深度求索": DeepSeekPersistRepository,
}


async def get_company_opinion_serv(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> CompanyOpinionService:
    return CompanyOpinionService(
        company_rep=CompanyRepository(db=db, dbtrans=dbtrans),
        provider_rep=AiProviderRepository(db=db, dbtrans=dbtrans),
        prompt_rep=PromptRepository(db=db, dbtrans=dbtrans),
        opinion_rep=CompanyOpinionRepository(db=db, dbtrans=dbtrans),
        persist_repos={
            name: repo_cls(dbtrans=dbtrans)
            for name, repo_cls in PERSIST_REPOSITORIES.items()
        },
    )


DependsCompanyOpinionService = Annotated[
    CompanyOpinionService, Depends(get_company_opinion_serv)
]
