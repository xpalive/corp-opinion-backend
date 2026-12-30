from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.opinion import DependsOpinionCacheService
from backend.app.opinion.opinion_model import OpinionCard
from backend.app.opinion.opinion_schema import (
    OpinionDetailParam,
    OpinionQueryParam,
    OpinionSearchParam,
)
from backend.common.pagination import DependsPagination, PageData
from backend.common.response_code import CustomResponse, CustomResponseCode
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/company_opinion_cache", tags=["企业舆情缓存"])


@router.post("/paginated", summary="分页获取企业舆情")
async def paginated(
    db: Annotated[AsyncSession, Depends(get_db)],
    page_info: DependsPagination,
    query: Annotated[OpinionQueryParam, Body()],
    serv: DependsOpinionCacheService,
) -> ResponseSchemaModel[PageData[OpinionCard]]:
    page: PageData[OpinionCard] = await serv.paginated(db, query, page_info)
    return response_base.success(data=page)


@router.post("/detail", summary="获取企业舆情结果详情")
async def detail(
    db: Annotated[AsyncSession, Depends(get_db)],
    param: Annotated[OpinionDetailParam, Body()],
    serv: DependsOpinionCacheService,
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.detail(db, param))
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.get("/status/{id}", summary="获取企业舆情缓存状态及分析结果")
async def get_status(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsOpinionCacheService,
    id: int = Path(..., description="缓存结果主键ID"),
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.get_status(db, id))
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.delete("/result/{id}", summary="删除企业舆情结果")
async def delete_result(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsOpinionCacheService,
    id: int = Path(..., description="结果主键ID"),
) -> ResponseModel:
    await serv.delete_result(db, id)
    return response_base.success()


@router.post("/search", summary="搜索并保存企业舆情")
async def search(
    serv: DependsOpinionCacheService,
    param: Annotated[OpinionSearchParam, Body()],
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.search(param))
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )
