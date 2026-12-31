from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.ds_agent.post_analyzers.registry import (
    get_analyzer_registry,
)
from backend.app.data_owner.data_owner_repository import DataOwnerRepository
from backend.app.post_analyzer.post_analyzer_model import (
    DataOwnerPostAnalyzer,
    PostAnalyzerOption,
)
from backend.app.post_analyzer.post_analyzer_repository import (
    DataOwnerPostAnalyzerRepository,
)
from backend.app.post_analyzer.post_analyzer_schema import DataOwnerPostAnalyzerParam


class PostAnalyzerService:
    def list_options(self) -> list[PostAnalyzerOption]:
        return [
            PostAnalyzerOption(
                key=definition.key,
                name=definition.name,
                prompt=definition.analyzer_cls.system_prompt,
            )
            for definition in get_analyzer_registry().values()
        ]

    async def list_all(
        self, db: AsyncSession, data_owner: str | None = None
    ) -> list[DataOwnerPostAnalyzer]:
        rows = await DataOwnerPostAnalyzerRepository(db).list_all(data_owner)
        owner_map = {
            owner.code: owner.name
            for owner in await DataOwnerRepository(db).list_all()
        }
        registry = get_analyzer_registry()
        result = []
        for row in rows:
            definition = registry.get(row.analyzer_key)
            result.append(
                DataOwnerPostAnalyzer(
                    id=row.id,
                    data_owner=row.data_owner,
                    data_owner_name=owner_map.get(row.data_owner, row.data_owner),
                    analyzer_key=row.analyzer_key,
                    analyzer_name=definition.name if definition else row.analyzer_key,
                    analyzer_prompt=(
                        definition.analyzer_cls.system_prompt if definition else ""
                    ),
                )
            )
        return result

    async def _validate(
        self,
        db: AsyncSession,
        param: DataOwnerPostAnalyzerParam,
        exclude_id: int | None = None,
    ) -> None:
        owner = await DataOwnerRepository(db).get_by_code(param.data_owner)
        if not owner:
            raise ValueError("数据归属不存在")
        if param.analyzer_key not in get_analyzer_registry():
            raise ValueError("不支持的筛选器")
        existing = await DataOwnerPostAnalyzerRepository(db).get_by_data_owner(
            param.data_owner
        )
        if existing and existing.id != exclude_id:
            raise ValueError("该数据归属已关联筛选器")

    async def create(
        self, db: AsyncSession, param: DataOwnerPostAnalyzerParam
    ) -> int:
        await self._validate(db, param)
        obj = await DataOwnerPostAnalyzerRepository(db).add(
            data_owner=param.data_owner,
            analyzer_key=param.analyzer_key,
        )
        return obj.id

    async def update(
        self, db: AsyncSession, id: int, param: DataOwnerPostAnalyzerParam
    ) -> None:
        rep = DataOwnerPostAnalyzerRepository(db)
        row = await rep.get_by_id(id)
        if not row:
            raise ValueError("配置不存在")
        await self._validate(db, param, exclude_id=id)
        await rep.update(
            id,
            data_owner=param.data_owner,
            analyzer_key=param.analyzer_key,
        )

    async def delete(self, db: AsyncSession, id: int) -> None:
        await DataOwnerPostAnalyzerRepository(db).delete(id)
