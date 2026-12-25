from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.tag import DependsTagService
from backend.app.tag.tag_model import Tag
from backend.app.tag.tag_schema import SubTagParam, TagMoveParam, TagParam
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/tag", tags=["标签"])


@router.get("/tree", summary="获取标签树")
async def tree(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsTagService,
    data_category: str | None = Query(None, description="数据分类"),
) -> ResponseSchemaModel[list[Tag]]:
    return response_base.success(data=await serv.tree(db, data_category))


@router.get("/categories", summary="获取数据分类列表")
async def categories(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsTagService,
) -> ResponseSchemaModel[list[str]]:
    return response_base.success(data=await serv.list_categories(db))


@router.get("/sub/names", summary="根据数据分类获取二级标签名称")
async def sub_tag_names(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsTagService,
    data_category: str = Query(..., description="数据分类"),
) -> ResponseSchemaModel[str]:
    tags = await serv.list_sub_tags_by_category(db, data_category)
    return response_base.success(data=",".join(tag.name for tag in tags))


@router.post("", summary="新增大标签")
async def create_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsTagService,
    param: Annotated[TagParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(
        data=await serv.create_tag(db, param.name, param.data_category)
    )


@router.put("/{id}", summary="修改大标签")
async def update_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsTagService,
    param: Annotated[TagParam, Body()],
    id: int = Path(..., description="大标签主键ID"),
) -> ResponseModel:
    await serv.update_tag(db, id, param.name, param.data_category)
    return response_base.success()


@router.delete("/{id}", summary="删除大标签")
async def delete_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsTagService,
    id: int = Path(..., description="大标签主键ID"),
) -> ResponseModel:
    await serv.delete_tag(db, id)
    return response_base.success()


@router.post("/sub", summary="新增小标签")
async def create_sub_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsTagService,
    param: Annotated[SubTagParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(
        data=await serv.create_sub_tag(
            db, param.tag_id, param.name, param.data_category
        )
    )


@router.put("/sub/{id}", summary="修改小标签")
async def update_sub_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsTagService,
    param: Annotated[TagParam, Body()],
    id: int = Path(..., description="小标签主键ID"),
) -> ResponseModel:
    await serv.update_sub_tag(db, id, param.name, param.data_category)
    return response_base.success()


@router.delete("/sub/{id}", summary="删除小标签")
async def delete_sub_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsTagService,
    id: int = Path(..., description="小标签主键ID"),
) -> ResponseModel:
    await serv.delete_sub_tag(db, id)
    return response_base.success()


@router.post("/move", summary="标签排序")
async def move(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsTagService,
    param: Annotated[TagMoveParam, Body()],
) -> ResponseModel:
    await serv.move(db, param.kind, param.id, param.direction)
    return response_base.success()
