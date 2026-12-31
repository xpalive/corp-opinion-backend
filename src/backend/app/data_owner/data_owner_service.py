from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.data_owner.data_owner_model import DataOwner
from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.data_owner.data_owner_schema import DataOwnerParam
from backend.utils.utils import orm_mapper


class DataOwnerService:
    async def list_all(
        self, db: AsyncSession, name: str | None = None
    ) -> list[DataOwner]:
        objs = await DataOwnerRepository(db).list_all(name)
        return orm_mapper.list_to_dto(objs=objs, dto_cls=DataOwner)

    async def create(self, db: AsyncSession, param: DataOwnerParam) -> int:
        obj = await DataOwnerRepository(db).add(**param.model_dump())
        return obj.id

    async def update(self, db: AsyncSession, id: int, param: DataOwnerParam) -> None:
        await DataOwnerRepository(db).update(id, **param.model_dump())

    async def delete(self, db: AsyncSession, id: int) -> None:
        await DataOwnerRepository(db).del_data_owner(id)
