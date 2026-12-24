from backend.app.ai_provider.ai_provider_model import AiProvider
from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import (
    get_provider_registry,
    load_config_template,
)
from backend.utils.mask_utils import SecretMasker


class AiProviderService:
    def __init__(self, rep: AiProviderRepository):
        self.rep = rep

    async def list_all(self, enabled_only: bool = False) -> list[AiProvider]:
        rows = {row.ai_key: row for row in await self.rep.list_all()}
        result = []
        for index, (provider_key, definition) in enumerate(
            get_provider_registry().items()
        ):
            row = rows.get(provider_key)
            if not row:
                row = await self.rep.add(
                    ai_key=provider_key,
                    ai_name=definition.name,
                    icon="",
                    config="{}",
                    enabled=True,
                    sort=0,
                )
            if enabled_only and not row.enabled:
                continue
            result.append(
                (
                    row.sort,
                    index,
                    AiProvider(
                        id=row.id,
                        ai_key=provider_key,
                        ai_name=definition.name,
                        icon=row.icon,
                        config_template=load_config_template(
                            definition.config_template_path
                        ),
                        config=SecretMasker.mask_config(row.config),
                        enabled=row.enabled,
                        sort=row.sort,
                    ),
                )
            )
        result.sort(key=lambda item: (item[0], item[1]))
        return [item[2] for item in result]

    async def _get_registered_provider(self, id: int):
        row = await self.rep.get_by_id(id)
        if not row:
            raise ValueError("供应商不存在")
        if row.ai_key not in get_provider_registry():
            raise ValueError("不支持的供应商")
        return row

    async def update_config(self, id: int, config: str) -> None:
        row = await self._get_registered_provider(id)
        merged_config = SecretMasker.merge_masked_config(config, row.config)
        await self.rep.update(id, config=merged_config)

    async def update_enabled(self, id: int, enabled: bool) -> None:
        await self._get_registered_provider(id)
        await self.rep.update(id, enabled=enabled)

    async def update_icon(self, id: int, icon: str) -> None:
        await self._get_registered_provider(id)
        await self.rep.update(id, icon=icon)

    async def update_sort(self, id: int, sort: int) -> None:
        await self._get_registered_provider(id)
        await self.rep.update(id, sort=sort)
