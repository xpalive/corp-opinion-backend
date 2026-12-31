from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.cron_expression.cron_expression_model import CronExpressionDB


class CronExpressionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(self, description: str | None = None) -> list[CronExpressionDB]:
        stmt = select(CronExpressionDB)
        if description:
            stmt = stmt.where(CronExpressionDB.description.like(f"%{description}%"))
        stmt = stmt.order_by(CronExpressionDB.sort, CronExpressionDB.id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> CronExpressionDB | None:
        stmt = select(CronExpressionDB).where(CronExpressionDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def find_neighbor(
        self, current: CronExpressionDB, direction: str
    ) -> CronExpressionDB | None:
        stmt = select(CronExpressionDB)
        if direction == "up":
            stmt = stmt.where(CronExpressionDB.sort < current.sort).order_by(
                CronExpressionDB.sort.desc(), CronExpressionDB.id.desc()
            )
        else:
            stmt = stmt.where(CronExpressionDB.sort > current.sort).order_by(
                CronExpressionDB.sort.asc(), CronExpressionDB.id.asc()
            )
        return (await self.session.execute(stmt.limit(1))).scalar_one_or_none()

    async def swap_sorts(
        self, first: CronExpressionDB, second: CronExpressionDB
    ) -> None:
        # 先缓存原始排序值，避免第一条 update 同步 ORM 对象后导致交换失效
        first_sort, second_sort = first.sort, second.sort
        await self.session.execute(
            update(CronExpressionDB)
            .where(CronExpressionDB.id == first.id)
            .values(sort=second_sort)
        )
        await self.session.execute(
            update(CronExpressionDB)
            .where(CronExpressionDB.id == second.id)
            .values(sort=first_sort)
        )

    async def max_sort(self) -> int:
        stmt = select(func.max(CronExpressionDB.sort))
        value = (await self.session.execute(stmt)).scalar_one_or_none()
        return value if value is not None else -1

    async def add(self, **values) -> CronExpressionDB:
        obj = CronExpressionDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(CronExpressionDB).where(CronExpressionDB.id == id).values(**values)
        )

    async def delete(self, id: int) -> None:
        await self.session.execute(
            delete(CronExpressionDB).where(CronExpressionDB.id == id)
        )
