from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.scheduled_task.scheduled_task_model import ScheduledTaskDB


class ScheduledTaskRepository:
    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def list_all(self, name: str | None = None) -> list[ScheduledTaskDB]:
        stmt = select(ScheduledTaskDB)
        if name:
            stmt = stmt.where(ScheduledTaskDB.name.like(f"%{name}%"))
        stmt = stmt.order_by(ScheduledTaskDB.id)
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> ScheduledTaskDB | None:
        stmt = select(ScheduledTaskDB).where(ScheduledTaskDB.id == id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> ScheduledTaskDB:
        obj = ScheduledTaskDB(**values)
        self.dbtrans.add(obj)
        await self.dbtrans.commit()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.dbtrans.execute(
            update(ScheduledTaskDB).where(ScheduledTaskDB.id == id).values(**values)
        )
        await self.dbtrans.commit()

    async def delete(self, id: int) -> None:
        await self.dbtrans.execute(
            delete(ScheduledTaskDB).where(ScheduledTaskDB.id == id)
        )
        await self.dbtrans.commit()
