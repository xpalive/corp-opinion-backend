from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.post_analyzer.post_analyzer_model import DataOwnerPostAnalyzerDB


class DataOwnerPostAnalyzerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(
        self, data_owner: str | None = None
    ) -> list[DataOwnerPostAnalyzerDB]:
        stmt = select(DataOwnerPostAnalyzerDB)
        if data_owner:
            stmt = stmt.where(DataOwnerPostAnalyzerDB.data_owner == data_owner)
        stmt = stmt.order_by(DataOwnerPostAnalyzerDB.id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> DataOwnerPostAnalyzerDB | None:
        stmt = select(DataOwnerPostAnalyzerDB).where(DataOwnerPostAnalyzerDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_data_owner(
        self, data_owner: str
    ) -> DataOwnerPostAnalyzerDB | None:
        stmt = select(DataOwnerPostAnalyzerDB).where(
            DataOwnerPostAnalyzerDB.data_owner == data_owner
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_analyzer_key(self, data_owner: str) -> str | None:
        row = await self.get_by_data_owner(data_owner)
        return row.analyzer_key if row else None

    async def add(self, **values) -> DataOwnerPostAnalyzerDB:
        obj = DataOwnerPostAnalyzerDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(DataOwnerPostAnalyzerDB)
            .where(DataOwnerPostAnalyzerDB.id == id)
            .values(**values)
        )

    async def delete(self, id: int) -> None:
        await self.session.execute(
            delete(DataOwnerPostAnalyzerDB).where(DataOwnerPostAnalyzerDB.id == id)
        )
