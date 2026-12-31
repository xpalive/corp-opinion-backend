from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.cron_expression import DependsCronExpressionService
from backend.app.cron_expression.cron_expression_model import CronExpression
from backend.app.cron_expression.cron_expression_schema import (
    CronExpressionMoveParam,
    CronExpressionParam,
)
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/cron_expression", tags=["定时策略管理"])


@router.get("/list", summary="获取Cron表达式列表")
async def list_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsCronExpressionService,
    description: str | None = Query(None, description="表达式说明（模糊匹配）"),
) -> ResponseSchemaModel[list[CronExpression]]:
    return response_base.success(data=await serv.list_all(db, description))


@router.post("", summary="新增Cron表达式")
async def create(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCronExpressionService,
    param: Annotated[CronExpressionParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.create(db, param))


@router.put("/{id}", summary="修改Cron表达式")
async def update(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCronExpressionService,
    param: Annotated[CronExpressionParam, Body()],
    id: int = Path(..., description="Cron表达式主键ID"),
) -> ResponseModel:
    await serv.update(db, id, param)
    return response_base.success()


@router.delete("/{id}", summary="删除Cron表达式")
async def delete(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCronExpressionService,
    id: int = Path(..., description="Cron表达式主键ID"),
) -> ResponseModel:
    await serv.delete(db, id)
    return response_base.success()


@router.post("/move", summary="Cron表达式排序")
async def move(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCronExpressionService,
    param: Annotated[CronExpressionMoveParam, Body()],
) -> ResponseModel:
    await serv.move(db, param.id, param.direction)
    return response_base.success()
