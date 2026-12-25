from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_model import AiProviderDB


class AiProviderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(self) -> list[AiProviderDB]:
        stmt = select(AiProviderDB).order_by(AiProviderDB.id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> AiProviderDB | None:
        stmt = select(AiProviderDB).where(AiProviderDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> AiProviderDB:
        obj = AiProviderDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(AiProviderDB).where(AiProviderDB.id == id).values(**values)
        )
