from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.scheduled_task import DependsScheduledTaskService
from backend.app.scheduled_task.scheduled_task_model import (
    ScheduledTask,
    TaskRuntime,
    TaskTypeOption,
)
from backend.app.scheduled_task.scheduled_task_schema import ScheduledTaskParam
from backend.common.response_code import CustomResponse, CustomResponseCode
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/scheduled_task", tags=["定时任务管理"])


@router.get("/types", summary="获取任务类型列表")
async def list_types(
    serv: DependsScheduledTaskService,
) -> ResponseSchemaModel[list[TaskTypeOption]]:
    return response_base.success(data=await serv.list_types())


@router.get("/list", summary="获取定时任务列表")
async def list_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsScheduledTaskService,
    name: str | None = Query(None, description="任务名称"),
) -> ResponseSchemaModel[list[ScheduledTask]]:
    return response_base.success(data=await serv.list_all(db, name))


@router.post("", summary="新增定时任务")
async def create(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsScheduledTaskService,
    param: Annotated[ScheduledTaskParam, Body()],
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.create(db, param))
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.put("/{id}", summary="修改定时任务")
async def update(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsScheduledTaskService,
    param: Annotated[ScheduledTaskParam, Body()],
    id: int = Path(..., description="任务主键ID"),
) -> ResponseModel:
    try:
        await serv.update(db, id, param)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.delete("/{id}", summary="删除定时任务")
async def delete(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsScheduledTaskService,
    id: int = Path(..., description="任务主键ID"),
) -> ResponseModel:
    await serv.delete(db, id)
    return response_base.success()


@router.post("/{id}/start", summary="启动定时任务")
async def start(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsScheduledTaskService,
    id: int = Path(..., description="任务主键ID"),
) -> ResponseModel:
    try:
        await serv.start_task(db, id)
        return response_base.success()
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.post("/{id}/stop", summary="停止定时任务")
async def stop(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsScheduledTaskService,
    id: int = Path(..., description="任务主键ID"),
) -> ResponseModel:
    try:
        await serv.stop_task(db, id)
        return response_base.success()
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.post("/{id}/run", summary="手动触发任务立即执行一次")
async def run_now(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsScheduledTaskService,
    id: int = Path(..., description="任务主键ID"),
) -> ResponseModel:
    try:
        await serv.run_now(db, id)
        return response_base.success()
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.post("/{id}/interrupt", summary="中断当前正在执行的任务")
async def interrupt(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsScheduledTaskService,
    id: int = Path(..., description="任务主键ID"),
) -> ResponseModel:
    try:
        await serv.interrupt_task(db, id)
        return response_base.success()
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.get("/{id}/runtime", summary="获取任务运行快照")
async def runtime(
    serv: DependsScheduledTaskService,
    id: int = Path(..., description="任务主键ID"),
) -> ResponseSchemaModel[TaskRuntime]:
    return response_base.success(data=await serv.runtime(id))
