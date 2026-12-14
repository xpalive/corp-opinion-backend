from typing import Annotated

from fastapi import APIRouter, Body, Path

from backend.app.data_owner import DependsDataOwnerService
from backend.app.data_owner.data_owner_model import DataOwner
from backend.app.data_owner.data_owner_schema import DataOwnerParam
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)

router = APIRouter(prefix="/data_owner", tags=["数据归属"])


@router.get("/list", summary="获取数据归属列表")
async def list_all(serv: DependsDataOwnerService) -> ResponseSchemaModel[list[DataOwner]]:
    return response_base.success(data=await serv.list_all())


@router.post("", summary="新增数据归属")
async def create(
    serv: DependsDataOwnerService,
    param: Annotated[DataOwnerParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.create(param))


@router.put("/{id}", summary="修改数据归属")
async def update(
    serv: DependsDataOwnerService,
    param: Annotated[DataOwnerParam, Body()],
    id: int = Path(..., description="数据归属主键ID"),
) -> ResponseModel:
    await serv.update(id, param)
    return response_base.success()


@router.delete("/{id}", summary="删除数据归属")
async def delete(
    serv: DependsDataOwnerService,
    id: int = Path(..., description="数据归属主键ID"),
) -> ResponseModel:
    await serv.delete(id)
    return response_base.success()
