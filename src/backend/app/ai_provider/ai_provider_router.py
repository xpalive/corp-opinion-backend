from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider import DependsAiProviderService
from backend.app.ai_provider.ai_provider_model import AiProvider
from backend.app.ai_provider.ai_provider_schema import (
    AiProviderConfigParam,
    AiProviderEnabledParam,
    AiProviderIconParam,
    AiProviderSortParam,
)
from backend.common.response_code import CustomResponse, CustomResponseCode
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db_transaction

router = APIRouter(prefix="/ai_provider", tags=["AI搜索供应商"])


@router.get("/list", summary="获取供应商列表")
async def list_all(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAiProviderService,
    enabled_only: bool = Query(False, description="是否仅返回启用的供应商"),
) -> ResponseSchemaModel[list[AiProvider]]:
    return response_base.success(data=await serv.list_all(db, enabled_only))


@router.put("/{id}/config", summary="保存供应商配置项")
async def update_config(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAiProviderService,
    param: Annotated[AiProviderConfigParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    try:
        await serv.update_config(db, id, param.config)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.put("/{id}/enabled", summary="启用/禁用供应商")
async def update_enabled(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAiProviderService,
    param: Annotated[AiProviderEnabledParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    try:
        await serv.update_enabled(db, id, param.enabled)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.put("/{id}/icon", summary="保存供应商图标")
async def update_icon(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAiProviderService,
    param: Annotated[AiProviderIconParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    try:
        await serv.update_icon(db, id, param.icon)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.put("/{id}/sort", summary="保存供应商排序")
async def update_sort(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsAiProviderService,
    param: Annotated[AiProviderSortParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    try:
        await serv.update_sort(db, id, param.sort)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))
