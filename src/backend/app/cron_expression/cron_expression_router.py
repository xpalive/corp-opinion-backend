from typing import Annotated

from fastapi import APIRouter, Body, Path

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

router = APIRouter(prefix="/cron_expression", tags=["定时策略管理"])


@router.get("/list", summary="获取Cron表达式列表")
async def list_all(
    serv: DependsCronExpressionService,
) -> ResponseSchemaModel[list[CronExpression]]:
    return response_base.success(data=await serv.list_all())


@router.post("", summary="新增Cron表达式")
async def create(
    serv: DependsCronExpressionService,
    param: Annotated[CronExpressionParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.create(param))


@router.put("/{id}", summary="修改Cron表达式")
async def update(
    serv: DependsCronExpressionService,
    param: Annotated[CronExpressionParam, Body()],
    id: int = Path(..., description="Cron表达式主键ID"),
) -> ResponseModel:
    await serv.update(id, param)
    return response_base.success()


@router.delete("/{id}", summary="删除Cron表达式")
async def delete(
    serv: DependsCronExpressionService,
    id: int = Path(..., description="Cron表达式主键ID"),
) -> ResponseModel:
    await serv.delete(id)
    return response_base.success()


@router.post("/move", summary="Cron表达式排序")
async def move(
    serv: DependsCronExpressionService,
    param: Annotated[CronExpressionMoveParam, Body()],
) -> ResponseModel:
    await serv.move(param.id, param.direction)
    return response_base.success()
