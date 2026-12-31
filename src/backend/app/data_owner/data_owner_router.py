from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.data_owner import DependsDataOwnerService
from backend.app.data_owner.data_owner_model import DataOwner
from backend.app.data_owner.data_owner_schema import DataOwnerParam
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/data_owner", tags=["数据归属"])


@router.get("/list", summary="获取数据归属列表")
async def list_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsDataOwnerService,
    name: str | None = Query(None, description="数据标签名称（模糊匹配）"),
) -> ResponseSchemaModel[list[DataOwner]]:
    return response_base.success(data=await serv.list_all(db, name))


@router.post("", summary="新增数据归属")
async def create(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsDataOwnerService,
    param: Annotated[DataOwnerParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.create(db, param))


@router.put("/{id}", summary="修改数据归属")
async def update(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsDataOwnerService,
    param: Annotated[DataOwnerParam, Body()],
    id: int = Path(..., description="数据归属主键ID"),
) -> ResponseModel:
    await serv.update(db, id, param)
    return response_base.success()


@router.delete("/{id}", summary="删除数据归属")
async def delete(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsDataOwnerService,
    id: int = Path(..., description="数据归属主键ID"),
) -> ResponseModel:
    await serv.delete(db, id)
    return response_base.success()
