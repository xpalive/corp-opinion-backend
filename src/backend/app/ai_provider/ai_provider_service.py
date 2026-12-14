from backend.app.ai_provider.ai_provider_model import AiProvider
from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.ai_provider_schema import (
    AiProviderCreateParam,
    AiProviderUpdateParam,
)
from backend.utils.utils import orm_mapper


class AiProviderService:
    def __init__(self, rep: AiProviderRepository):
        self.rep = rep

    async def list_all(self) -> list[AiProvider]:
        return orm_mapper.list_to_dto(objs=await self.rep.list_all(), dto_cls=AiProvider)

    async def create(self, param: AiProviderCreateParam) -> int:
        if await self.rep.get_by_name(param.name):
            raise ValueError("供应商名称已存在")
        obj = await self.rep.add(
            name=param.name,
            icon=param.icon,
            config_template="{}",
            config="{}",
            enabled=True,
        )
        return obj.id

    async def update(self, id: int, param: AiProviderUpdateParam) -> None:
        row = await self.rep.get_by_name(param.name)
        if row and row.id != id:
            raise ValueError("供应商名称已存在")
        await self.rep.update(id, name=param.name, icon=param.icon)

    async def update_template(self, id: int, config_template: str) -> None:
        await self.rep.update(id, config_template=config_template)

    async def update_config(self, id: int, config: str) -> None:
        await self.rep.update(id, config=config)

    async def update_enabled(self, id: int, enabled: bool) -> None:
        await self.rep.update(id, enabled=enabled)

    async def delete(self, id: int) -> None:
        await self.rep.del_ai_provider(id)
