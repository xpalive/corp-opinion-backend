from typing import Annotated

from fastapi import Depends

from backend.app.cron_expression.cron_expression_service import CronExpressionService


def get_cron_expression_serv() -> CronExpressionService:
    return CronExpressionService()


DependsCronExpressionService = Annotated[
    CronExpressionService, Depends(get_cron_expression_serv)
]
