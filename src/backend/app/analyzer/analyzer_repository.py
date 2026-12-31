from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.analyzer.analyzer_model import DataOwnerAnalyzerDB


class DataOwnerAnalyzerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(
        self, data_owner: str | None = None
    ) -> list[DataOwnerAnalyzerDB]:
        stmt = select(DataOwnerAnalyzerDB)
        if data_owner:
            stmt = stmt.where(DataOwnerAnalyzerDB.data_owner == data_owner)
        stmt = stmt.order_by(DataOwnerAnalyzerDB.id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> DataOwnerAnalyzerDB | None:
        stmt = select(DataOwnerAnalyzerDB).where(DataOwnerAnalyzerDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_data_owner(self, data_owner: str) -> DataOwnerAnalyzerDB | None:
        stmt = select(DataOwnerAnalyzerDB).where(
            DataOwnerAnalyzerDB.data_owner == data_owner
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_analyzer_key(self, data_owner: str) -> str | None:
        row = await self.get_by_data_owner(data_owner)
        return row.analyzer_key if row else None

    async def add(self, **values) -> DataOwnerAnalyzerDB:
        obj = DataOwnerAnalyzerDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(DataOwnerAnalyzerDB).where(DataOwnerAnalyzerDB.id == id).values(**values)
        )

    async def delete(self, id: int) -> None:
        await self.session.execute(
            delete(DataOwnerAnalyzerDB).where(DataOwnerAnalyzerDB.id == id)
        )
