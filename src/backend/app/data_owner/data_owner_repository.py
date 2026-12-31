from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.data_owner.data_owner_model import DataOwnerDB


class DataOwnerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(self, name: str | None = None) -> list[DataOwnerDB]:
        stmt = select(DataOwnerDB)
        if name:
            stmt = stmt.where(DataOwnerDB.name.like(f"%{name}%"))
        stmt = stmt.order_by(DataOwnerDB.sort, DataOwnerDB.id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_code(self, code: str) -> DataOwnerDB | None:
        stmt = select(DataOwnerDB).where(DataOwnerDB.code == code)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> DataOwnerDB:
        obj = DataOwnerDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(DataOwnerDB).where(DataOwnerDB.id == id).values(**values)
        )

    async def del_data_owner(self, id: int) -> None:
        await self.session.execute(delete(DataOwnerDB).where(DataOwnerDB.id == id))
