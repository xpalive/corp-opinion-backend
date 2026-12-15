from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_model import AiProviderDB


class AiProviderRepository:
    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def list_all(self) -> list[AiProviderDB]:
        stmt = select(AiProviderDB).order_by(AiProviderDB.id)
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> AiProviderDB | None:
        stmt = select(AiProviderDB).where(AiProviderDB.id == id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_by_name(self, name: str) -> AiProviderDB | None:
        stmt = select(AiProviderDB).where(AiProviderDB.name == name)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> AiProviderDB:
        obj = AiProviderDB(**values)
        self.dbtrans.add(obj)
        await self.dbtrans.commit()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.dbtrans.execute(
            update(AiProviderDB).where(AiProviderDB.id == id).values(**values)
        )
        await self.dbtrans.commit()

    async def del_ai_provider(self, id: int) -> None:
        await self.dbtrans.execute(delete(AiProviderDB).where(AiProviderDB.id == id))
        await self.dbtrans.commit()
