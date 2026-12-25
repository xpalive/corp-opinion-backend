from typing import Annotated

from fastapi import Depends

from backend.app.scheduled_task.scheduled_task_service import ScheduledTaskService


def get_scheduled_task_serv() -> ScheduledTaskService:
    return ScheduledTaskService()


DependsScheduledTaskService = Annotated[
    ScheduledTaskService, Depends(get_scheduled_task_serv)
]
