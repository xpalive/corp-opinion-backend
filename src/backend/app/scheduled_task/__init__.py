from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.scheduled_task.scheduled_task_repository import (
    ScheduledTaskRepository,
)
from backend.app.scheduled_task.scheduled_task_service import ScheduledTaskService
from backend.database.db import get_db, get_db_transaction


async def get_scheduled_task_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> ScheduledTaskRepository:
    return ScheduledTaskRepository(db=db, dbtrans=dbtrans)


async def get_scheduled_task_serv(
    rep: Annotated[ScheduledTaskRepository, Depends(get_scheduled_task_repo)],
) -> ScheduledTaskService:
    return ScheduledTaskService(rep)


DependsScheduledTaskService = Annotated[
    ScheduledTaskService, Depends(get_scheduled_task_serv)
]
DependsScheduledTaskRepository = Annotated[
    ScheduledTaskRepository, Depends(get_scheduled_task_repo)
]
