from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.data_owner.data_owner_model import DataOwnerDB


class DataOwnerRepository:
    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def list_all(self) -> list[DataOwnerDB]:
        stmt = select(DataOwnerDB).order_by(DataOwnerDB.sort, DataOwnerDB.id)
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_by_code(self, code: str) -> DataOwnerDB | None:
        stmt = select(DataOwnerDB).where(DataOwnerDB.code == code)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> DataOwnerDB:
        obj = DataOwnerDB(**values)
        self.dbtrans.add(obj)
        await self.dbtrans.commit()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.dbtrans.execute(
            update(DataOwnerDB).where(DataOwnerDB.id == id).values(**values)
        )
        await self.dbtrans.commit()

    async def del_data_owner(self, id: int) -> None:
        await self.dbtrans.execute(delete(DataOwnerDB).where(DataOwnerDB.id == id))
        await self.dbtrans.commit()
