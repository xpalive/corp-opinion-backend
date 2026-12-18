from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.cron_expression.cron_expression_repository import (
    CronExpressionRepository,
)
from backend.app.cron_expression.cron_expression_service import CronExpressionService
from backend.database.db import get_db, get_db_transaction


async def get_cron_expression_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
) -> CronExpressionRepository:
    return CronExpressionRepository(db=db, dbtrans=dbtrans)


async def get_cron_expression_serv(
    rep: Annotated[CronExpressionRepository, Depends(get_cron_expression_repo)],
) -> CronExpressionService:
    return CronExpressionService(rep)


DependsCronExpressionService = Annotated[
    CronExpressionService, Depends(get_cron_expression_serv)
]
DependsCronExpressionRepository = Annotated[
    CronExpressionRepository, Depends(get_cron_expression_repo)
]
