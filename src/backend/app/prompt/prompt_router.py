from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.prompt import DependsPromptService
from backend.app.prompt.prompt_model import Prompt
from backend.app.prompt.prompt_schema import PromptMoveParam, PromptParam
from backend.common.pagination import DependsPagination, PageData
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/prompt", tags=["提示词"])


@router.get("/list", summary="获取指定数据归属及通用的提示词列表")
async def list_by_owner(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsPromptService,
    data_owner: str = Query(..., description="数据归属"),
) -> ResponseSchemaModel[list[Prompt]]:
    return response_base.success(data=await serv.list_by_owner(db, data_owner))


@router.post("/paginated", summary="分页获取提示词")
async def paginated(
    db: Annotated[AsyncSession, Depends(get_db)],
    page_info: DependsPagination,
    serv: DependsPromptService,
    name: str | None = Query(None, description="提示词名称（模糊匹配）"),
) -> ResponseSchemaModel[PageData[Prompt]]:
    page: PageData[Prompt] = await serv.paginated(db, page_info, name)
    return response_base.success(data=page)


@router.post("", summary="新增提示词")
async def create(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsPromptService,
    param: Annotated[PromptParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.create(db, param))


@router.put("/{id}", summary="修改提示词")
async def update(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsPromptService,
    param: Annotated[PromptParam, Body()],
    id: int = Path(..., description="提示词主键ID"),
) -> ResponseModel:
    await serv.update(db, id, param)
    return response_base.success()


@router.delete("/{id}", summary="删除提示词")
async def delete(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsPromptService,
    id: int = Path(..., description="提示词主键ID"),
) -> ResponseModel:
    await serv.delete(db, id)
    return response_base.success()


@router.post("/move", summary="提示词排序")
async def move(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsPromptService,
    param: Annotated[PromptMoveParam, Body()],
) -> ResponseModel:
    await serv.move(db, param.id, param.direction)
    return response_base.success()
