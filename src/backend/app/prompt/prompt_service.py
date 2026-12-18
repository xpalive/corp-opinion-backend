import re

from backend.app.prompt.prompt_model import Prompt
from backend.app.prompt.prompt_repository import PromptRepository
from backend.app.prompt.prompt_schema import PromptParam
from backend.common.pagination import PageData, PaginationParam
from backend.utils.utils import orm_mapper, page_mapper


class PromptService:
    def __init__(self, rep: PromptRepository):
        self.rep = rep

    async def paginated(self, page_info: PaginationParam) -> PageData[Prompt]:
        objs = await self.rep.paginated(page_info)
        total = await self.rep.count()
        return page_mapper.build_page_data(
            objs=objs, dto_cls=Prompt, pagination_param=page_info, total=total
        )

    async def list_by_owner(self, data_owner: str) -> list[Prompt]:
        objs = await self.rep.list_by_owner(data_owner)
        return orm_mapper.list_to_dto(objs=objs, dto_cls=Prompt)

    async def create(self, param: PromptParam) -> int:
        sort = await self.rep.max_sort() + 1
        obj = await self.rep.add(**param.model_dump(), sort=sort)
        return obj.id

    async def update(self, id: int, param: PromptParam) -> None:
        await self.rep.update(id, **param.model_dump())

    async def delete(self, id: int) -> None:
        await self.rep.delete(id)

    async def move(self, id: int, direction: str) -> None:
        current = await self.rep.get_by_id(id)
        if not current:
            return
        neighbor = await self.rep.find_neighbor(current, direction)
        if not neighbor:
            return
        await self.rep.swap_sorts(current, neighbor)

    @staticmethod
    def replace_placeholders(content: str, params: list[str]) -> str:
        """按 $...$ 出现的顺序依次替换为 params 中的内容"""
        values = iter(params)
        return re.sub(r"\$[^$]*\$", lambda match: next(values, match.group()), content)
