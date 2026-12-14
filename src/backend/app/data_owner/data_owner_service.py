from backend.app.data_owner.data_owner_model import DataOwner
from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.data_owner.data_owner_schema import DataOwnerParam
from backend.utils.utils import orm_mapper


class DataOwnerService:
    def __init__(self, rep: DataOwnerRepository):
        self.rep = rep

    async def list_all(self) -> list[DataOwner]:
        return orm_mapper.list_to_dto(objs=await self.rep.list_all(), dto_cls=DataOwner)

    async def create(self, param: DataOwnerParam) -> int:
        obj = await self.rep.add(**param.model_dump())
        return obj.id

    async def update(self, id: int, param: DataOwnerParam) -> None:
        await self.rep.update(id, **param.model_dump())

    async def delete(self, id: int) -> None:
        await self.rep.del_data_owner(id)
