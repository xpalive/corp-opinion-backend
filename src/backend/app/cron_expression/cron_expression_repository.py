from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.cron_expression.cron_expression_model import CronExpressionDB


class CronExpressionRepository:
    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def list_all(self) -> list[CronExpressionDB]:
        stmt = select(CronExpressionDB).order_by(
            CronExpressionDB.sort, CronExpressionDB.id
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> CronExpressionDB | None:
        stmt = select(CronExpressionDB).where(CronExpressionDB.id == id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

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
        return (await self.db.execute(stmt.limit(1))).scalar_one_or_none()

    async def swap_sorts(
        self, first: CronExpressionDB, second: CronExpressionDB
    ) -> None:
        await self.dbtrans.execute(
            update(CronExpressionDB)
            .where(CronExpressionDB.id == first.id)
            .values(sort=second.sort)
        )
        await self.dbtrans.execute(
            update(CronExpressionDB)
            .where(CronExpressionDB.id == second.id)
            .values(sort=first.sort)
        )
        await self.dbtrans.commit()

    async def max_sort(self) -> int:
        stmt = select(func.max(CronExpressionDB.sort))
        value = (await self.db.execute(stmt)).scalar_one_or_none()
        return value if value is not None else -1

    async def add(self, **values) -> CronExpressionDB:
        obj = CronExpressionDB(**values)
        self.dbtrans.add(obj)
        await self.dbtrans.commit()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.dbtrans.execute(
            update(CronExpressionDB).where(CronExpressionDB.id == id).values(**values)
        )
        await self.dbtrans.commit()

    async def delete(self, id: int) -> None:
        await self.dbtrans.execute(
            delete(CronExpressionDB).where(CronExpressionDB.id == id)
        )
        await self.dbtrans.commit()
