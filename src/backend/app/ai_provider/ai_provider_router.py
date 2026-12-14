from typing import Annotated

from fastapi import APIRouter, Body, Path

from backend.app.ai_provider import DependsAiProviderService
from backend.app.ai_provider.ai_provider_model import AiProvider
from backend.app.ai_provider.ai_provider_schema import (
    AiProviderConfigParam,
    AiProviderCreateParam,
    AiProviderEnabledParam,
    AiProviderTemplateParam,
    AiProviderUpdateParam,
)
from backend.common.response_code import CustomResponse
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)

router = APIRouter(prefix="/ai_provider", tags=["AI搜索供应商"])


@router.get("/list", summary="获取供应商列表")
async def list_all(serv: DependsAiProviderService) -> ResponseSchemaModel[list[AiProvider]]:
    return response_base.success(data=await serv.list_all())


@router.post("", summary="新增供应商")
async def create(
    serv: DependsAiProviderService,
    param: Annotated[AiProviderCreateParam, Body()],
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.create(param))
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=400, msg=str(e)))


@router.put("/{id}", summary="修改供应商")
async def update(
    serv: DependsAiProviderService,
    param: Annotated[AiProviderUpdateParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    try:
        await serv.update(id, param)
        return response_base.success()
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=400, msg=str(e)))


@router.put("/{id}/template", summary="保存供应商模版说明")
async def update_template(
    serv: DependsAiProviderService,
    param: Annotated[AiProviderTemplateParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    await serv.update_template(id, param.config_template)
    return response_base.success()


@router.put("/{id}/config", summary="保存供应商配置项")
async def update_config(
    serv: DependsAiProviderService,
    param: Annotated[AiProviderConfigParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    await serv.update_config(id, param.config)
    return response_base.success()


@router.put("/{id}/enabled", summary="启用/禁用供应商")
async def update_enabled(
    serv: DependsAiProviderService,
    param: Annotated[AiProviderEnabledParam, Body()],
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    await serv.update_enabled(id, param.enabled)
    return response_base.success()


@router.delete("/{id}", summary="删除供应商")
async def delete(
    serv: DependsAiProviderService,
    id: int = Path(..., description="供应商主键ID"),
) -> ResponseModel:
    await serv.delete(id)
    return response_base.success()
