from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.analyzer import DependsAnalyzerService
from backend.app.analyzer.analyzer_model import AnalyzerOption, DataOwnerAnalyzer
from backend.app.analyzer.analyzer_schema import DataOwnerAnalyzerParam
from backend.common.response_code import CustomResponse, CustomResponseCode
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/analyzer", tags=["AI分析器配置"])


@router.get("/options", summary="获取已注册的分析器列表")
async def list_options(
    serv: DependsAnalyzerService,
) -> ResponseSchemaModel[list[AnalyzerOption]]:
    return response_base.success(data=serv.list_options())


@router.get("/list", summary="获取数据归属与分析器关联列表")
async def list_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsAnalyzerService,
    data_owner: str | None = Query(None, description="数据归属"),
) -> ResponseSchemaModel[list[DataOwnerAnalyzer]]:
    return response_base.success(data=await serv.list_all(db, data_owner))


@router.post("", summary="新增数据归属与分析器关联")
async def create(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAnalyzerService,
    param: Annotated[DataOwnerAnalyzerParam, Body()],
) -> ResponseSchemaModel[int]:
    try:
        return response_base.success(data=await serv.create(db, param))
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.put("/{id}", summary="修改数据归属与分析器关联")
async def update(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAnalyzerService,
    param: Annotated[DataOwnerAnalyzerParam, Body()],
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


@router.delete("/{id}", summary="删除数据归属与分析器关联")
async def delete(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAnalyzerService,
    id: int = Path(..., description="配置主键ID"),
) -> ResponseModel:
    await serv.delete(db, id)
    return response_base.success()
