from collections import defaultdict
from typing import Literal

from backend.app.tag.tag_model import SubTag, SubTagDB, Tag, TagDB
from backend.app.tag.tag_repository import TagRepository
from backend.utils.utils import orm_mapper


def _next_sort(rows: list) -> int:
    """取同层标签的最大排序值 +1，新增的排在末尾"""
    return max((row.sort for row in rows), default=-1) + 1


class TagService:
    def __init__(self, rep: TagRepository):
        self.rep = rep

    async def tree(self) -> list[Tag]:
        tags = await self.rep.list_all(TagDB)
        subs = await self.rep.list_all(SubTagDB)
        sub_map: dict[int, list[SubTag]] = defaultdict(list)
        for sub in subs:
            sub_map[sub.tag_id].append(SubTag(**orm_mapper.to_dict(sub)))
        return [Tag(**orm_mapper.to_dict(tag), children=sub_map[tag.id]) for tag in tags]

    async def list_categories(self) -> list[str]:
        return await self.rep.list_categories()

    async def list_sub_tags_by_category(self, data_category: str) -> list[SubTag]:
        rows = await self.rep.list_sub_tags_by_category(data_category)
        return orm_mapper.list_to_dto(objs=rows, dto_cls=SubTag)

    async def create_tag(self, name: str, data_category: str) -> int:
        rows = await self.rep.list_all(TagDB)
        obj = await self.rep.add(
            TagDB, name=name, data_category=data_category, sort=_next_sort(rows)
        )
        return obj.id

    async def create_sub_tag(self, tag_id: int, name: str, data_category: str) -> int:
        rows = [row for row in await self.rep.list_all(SubTagDB) if row.tag_id == tag_id]
        obj = await self.rep.add(
            SubTagDB,
            tag_id=tag_id,
            name=name,
            data_category=data_category,
            sort=_next_sort(rows),
        )
        return obj.id

    async def update_tag(self, id: int, name: str, data_category: str) -> None:
        await self.rep.update(TagDB, id, name, data_category)

    async def update_sub_tag(self, id: int, name: str, data_category: str) -> None:
        await self.rep.update(SubTagDB, id, name, data_category)

    async def delete_tag(self, id: int) -> None:
        await self.rep.delete_tag(id)

    async def delete_sub_tag(self, id: int) -> None:
        await self.rep.delete_sub_tag(id)

    async def move(
        self,
        kind: Literal["tag", "sub"],
        id: int,
        direction: Literal["up", "down"],
    ) -> None:
        model = TagDB if kind == "tag" else SubTagDB
        rows = await self.rep.list_all(model)
        if model is SubTagDB:
            # 小标签只在所属大标签内排序
            tag_id = next(row.tag_id for row in rows if row.id == id)
            rows = [row for row in rows if row.tag_id == tag_id]
        index = next(index for index, row in enumerate(rows) if row.id == id)
        target = index - 1 if direction == "up" else index + 1
        if not 0 <= target < len(rows):
            return
        rows[index], rows[target] = rows[target], rows[index]
        await self.rep.save_sorts(model, rows)
