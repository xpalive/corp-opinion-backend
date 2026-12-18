from backend.app.cron_expression.cron_expression_model import CronExpression
from backend.app.cron_expression.cron_expression_repository import (
    CronExpressionRepository,
)
from backend.app.cron_expression.cron_expression_schema import CronExpressionParam
from backend.utils.utils import orm_mapper


class CronExpressionService:
    def __init__(self, rep: CronExpressionRepository):
        self.rep = rep

    async def list_all(self) -> list[CronExpression]:
        return orm_mapper.list_to_dto(
            objs=await self.rep.list_all(), dto_cls=CronExpression
        )

    async def create(self, param: CronExpressionParam) -> int:
        values = param.model_dump()
        if values["sort"] is None:
            values["sort"] = await self.rep.max_sort() + 1
        obj = await self.rep.add(**values)
        return obj.id

    async def update(self, id: int, param: CronExpressionParam) -> None:
        values = param.model_dump()
        if values["sort"] is None:
            values.pop("sort")
        await self.rep.update(id, **values)

    async def delete(self, id: int) -> None:
        await self.rep.delete(id)

    async def move(self, id: int, direction: str) -> None:
        current = await self.rep.get_by_id(id)
        if not current:
            return
        neighbor = await self.rep.find_neighbor(current, direction)
        if not neighbor:
            return
        await self.rep.swap_sorts(current, neighbor)
