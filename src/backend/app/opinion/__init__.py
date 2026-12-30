from typing import Annotated

from fastapi import Depends

from backend.app.opinion.opinion_cache_service import OpinionCacheService
from backend.app.opinion.opinion_detail_tag_service import OpinionDetailTagService
from backend.app.opinion.opinion_service import CompanyOpinionService


def get_company_opinion_serv() -> CompanyOpinionService:
    return CompanyOpinionService()


DependsCompanyOpinionService = Annotated[
    CompanyOpinionService, Depends(get_company_opinion_serv)
]


def get_opinion_cache_serv() -> OpinionCacheService:
    return OpinionCacheService()


DependsOpinionCacheService = Annotated[
    OpinionCacheService, Depends(get_opinion_cache_serv)
]


def get_opinion_detail_tag_serv() -> OpinionDetailTagService:
    return OpinionDetailTagService()


DependsOpinionDetailTagService = Annotated[
    OpinionDetailTagService, Depends(get_opinion_detail_tag_serv)
]
