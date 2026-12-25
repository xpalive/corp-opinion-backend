from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.scheduled_task.scheduled_task_model import ScheduledTaskDB


class ScheduledTaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(self, name: str | None = None) -> list[ScheduledTaskDB]:
        stmt = select(ScheduledTaskDB)
        if name:
            stmt = stmt.where(ScheduledTaskDB.name.like(f"%{name}%"))
        stmt = stmt.order_by(ScheduledTaskDB.id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> ScheduledTaskDB | None:
        stmt = select(ScheduledTaskDB).where(ScheduledTaskDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> ScheduledTaskDB:
        obj = ScheduledTaskDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(ScheduledTaskDB).where(ScheduledTaskDB.id == id).values(**values)
        )

    async def delete(self, id: int) -> None:
        await self.session.execute(
            delete(ScheduledTaskDB).where(ScheduledTaskDB.id == id)
        )
