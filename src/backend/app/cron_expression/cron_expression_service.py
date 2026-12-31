from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.cron_expression.cron_expression_model import CronExpression
from backend.app.cron_expression.cron_expression_repository import (
    CronExpressionRepository,
)
from backend.app.cron_expression.cron_expression_schema import CronExpressionParam
from backend.utils.utils import orm_mapper


class CronExpressionService:
    async def list_all(
        self, db: AsyncSession, description: str | None = None
    ) -> list[CronExpression]:
        objs = await CronExpressionRepository(db).list_all(description)
        return orm_mapper.list_to_dto(objs=objs, dto_cls=CronExpression)

    async def create(self, db: AsyncSession, param: CronExpressionParam) -> int:
        rep = CronExpressionRepository(db)
        values = param.model_dump()
        if values["sort"] is None:
            values["sort"] = await rep.max_sort() + 1
        obj = await rep.add(**values)
        return obj.id

    async def update(
        self, db: AsyncSession, id: int, param: CronExpressionParam
    ) -> None:
        values = param.model_dump()
        if values["sort"] is None:
            values.pop("sort")
        await CronExpressionRepository(db).update(id, **values)

    async def delete(self, db: AsyncSession, id: int) -> None:
        await CronExpressionRepository(db).delete(id)

    async def move(self, db: AsyncSession, id: int, direction: str) -> None:
        rep = CronExpressionRepository(db)
        current = await rep.get_by_id(id)
        if not current:
            return
        neighbor = await rep.find_neighbor(current, direction)
        if not neighbor:
            return
        await rep.swap_sorts(current, neighbor)
