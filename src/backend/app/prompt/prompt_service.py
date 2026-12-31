import re

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.prompt.prompt_model import Prompt
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.prompt.prompt_schema import PromptParam
from backend.common.pagination import PageData, PaginationParam
from backend.utils.utils import orm_mapper, page_mapper


class PromptService:
    async def paginated(
        self,
        db: AsyncSession,
        page_info: PaginationParam,
        name: str | None = None,
    ) -> PageData[Prompt]:
        rep = PromptRepository(db)
        objs = await rep.paginated(page_info, name)
        total = await rep.count(name)
        return page_mapper.build_page_data(
            objs=objs, dto_cls=Prompt, pagination_param=page_info, total=total
        )

    async def list_by_owner(self, db: AsyncSession, data_owner: str) -> list[Prompt]:
        objs = await PromptRepository(db).list_by_owner(data_owner)
        return orm_mapper.list_to_dto(objs=objs, dto_cls=Prompt)

    async def get_by_id(self, db: AsyncSession, id: int) -> Prompt | None:
        obj = await PromptRepository(db).get_by_id(id)
        if not obj:
            return None
        return orm_mapper.to_dto(obj, Prompt)

    async def create(self, db: AsyncSession, param: PromptParam) -> int:
        rep = PromptRepository(db)
        sort = await rep.max_sort() + 1
        obj = await rep.add(
            **param.model_dump(),
            prompt_type="用户提示词",
            sort=sort,
        )
        return obj.id

    async def update(self, db: AsyncSession, id: int, param: PromptParam) -> None:
        await PromptRepository(db).update(id, **param.model_dump())

    async def delete(self, db: AsyncSession, id: int) -> None:
        await PromptRepository(db).delete(id)

    async def move(self, db: AsyncSession, id: int, direction: str) -> None:
        rep = PromptRepository(db)
        current = await rep.get_by_id(id)
        if not current:
            return
        neighbor = await rep.find_neighbor(current, direction)
        if not neighbor:
            return
        await rep.swap_sorts(current, neighbor)

    @staticmethod
    def replace_placeholders(content: str, params: list[str]) -> str:
        """按 $...$ 出现的顺序依次替换为 params 中的内容"""
        values = iter(params)
        return re.sub(r"\$[^$]*\$", lambda match: next(values, match.group()), content)
