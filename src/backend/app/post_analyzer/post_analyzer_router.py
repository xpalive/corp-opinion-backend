from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.post_analyzer import DependsPostAnalyzerService
from backend.app.post_analyzer.post_analyzer_model import (
    DataOwnerPostAnalyzer,
    PostAnalyzerOption,
)
from backend.app.post_analyzer.post_analyzer_schema import DataOwnerPostAnalyzerParam
from backend.common.response_code import CustomResponse, CustomResponseCode
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/post_analyzer", tags=["AI筛选器配置"])


@router.get("/options", summary="获取已注册的筛选器列表")
async def list_options(
    serv: DependsPostAnalyzerService,
) -> ResponseSchemaModel[list[PostAnalyzerOption]]:
    return response_base.success(data=serv.list_options())


@router.get("/list", summary="获取数据归属与筛选器关联列表")
async def list_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsPostAnalyzerService,
    data_owner: str | None = Query(None, description="数据归属"),
) -> ResponseSchemaModel[list[DataOwnerPostAnalyzer]]:
    return response_base.success(data=await serv.list_all(db, data_owner))


@router.post("", summary="新增数据归属与筛选器关联")
async def create(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsPostAnalyzerService,
    param: Annotated[DataOwnerPostAnalyzerParam, Body()],
) -> ResponseSchemaModel[int]:
    try:
        return response_base.success(data=await serv.create(db, param))
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.put("/{id}", summary="修改数据归属与筛选器关联")
async def update(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsPostAnalyzerService,
    param: Annotated[DataOwnerPostAnalyzerParam, Body()],
    id: int = Path(..., description="配置主键ID"),
) -> ResponseModel:
    try:
        await serv.update(db, id, param)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.delete("/{id}", summary="删除数据归属与筛选器关联")
async def delete(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsPostAnalyzerService,
    id: int = Path(..., description="配置主键ID"),
) -> ResponseModel:
    await serv.delete(db, id)
    return response_base.success()
