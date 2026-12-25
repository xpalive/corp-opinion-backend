from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai_provider.ai_provider_model import AiProvider
from backend.app.ai_provider.ai_provider_repository import AiProviderRepository
from backend.app.ai_provider.provider_registry import (
    get_provider_registry,
    load_config_template,
)
from backend.utils.mask_utils import SecretMasker


class AiProviderService:
    async def get_by_id(self, db: AsyncSession, id: int) -> AiProvider | None:
        row = await AiProviderRepository(db).get_by_id(id)
        if not row:
            return None
        definition = get_provider_registry().get(row.ai_key)
        return AiProvider(
            id=row.id,
            ai_key=row.ai_key,
            ai_name=definition.name if definition else row.ai_name,
            icon=row.icon,
            config_template=(
                load_config_template(definition.config_template_path)
                if definition
                else ""
            ),
            config=SecretMasker.mask_config(row.config),
            enabled=row.enabled,
            sort=row.sort,
        )

    async def list_all(
        self, db: AsyncSession, enabled_only: bool = False
    ) -> list[AiProvider]:
        rep = AiProviderRepository(db)
        rows = {row.ai_key: row for row in await rep.list_all()}
        result = []
        for index, (provider_key, definition) in enumerate(
            get_provider_registry().items()
        ):
            row = rows.get(provider_key)
            if not row:
                row = await rep.add(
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

    async def _get_registered_provider(self, rep: AiProviderRepository, id: int):
        row = await rep.get_by_id(id)
        if not row:
            raise ValueError("供应商不存在")
        if row.ai_key not in get_provider_registry():
            raise ValueError("不支持的供应商")
        return row

    async def update_config(self, db: AsyncSession, id: int, config: str) -> None:
        rep = AiProviderRepository(db)
        row = await self._get_registered_provider(rep, id)
        merged_config = SecretMasker.merge_masked_config(config, row.config)
        await rep.update(id, config=merged_config)

    async def update_enabled(self, db: AsyncSession, id: int, enabled: bool) -> None:
        rep = AiProviderRepository(db)
        await self._get_registered_provider(rep, id)
        await rep.update(id, enabled=enabled)

    async def update_icon(self, db: AsyncSession, id: int, icon: str) -> None:
        rep = AiProviderRepository(db)
        await self._get_registered_provider(rep, id)
        await rep.update(id, icon=icon)

    async def update_sort(self, db: AsyncSession, id: int, sort: int) -> None:
        rep = AiProviderRepository(db)
        await self._get_registered_provider(rep, id)
        await rep.update(id, sort=sort)
