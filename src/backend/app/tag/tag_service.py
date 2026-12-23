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

    async def tree(self, data_category: str | None = None) -> list[Tag]:
        tags = await self.rep.list_all(TagDB)
        subs = await self.rep.list_all(SubTagDB)
        sub_map: dict[int, list[SubTag]] = defaultdict(list)
        for sub in subs:
            sub_map[sub.tag_id].append(SubTag(**orm_mapper.to_dict(sub)))
        keyword = (data_category or "").strip().lower()
        result: list[Tag] = []
        for tag in tags:
            children = sub_map[tag.id]
            if keyword and keyword not in tag.data_category.lower():
                # 一级标签不匹配时，只保留数据分类匹配的二级标签
                children = [s for s in children if keyword in s.data_category.lower()]
                if not children:
                    continue
            result.append(Tag(**orm_mapper.to_dict(tag), children=children))
        return result

    async def list_categories(self) -> list[str]:
        return await self.rep.list_categories()

    async def list_sub_tags_by_category(self, data_category: str) -> list[SubTag]:
        rows = await self.rep.list_sub_tags_by_category(data_category)
        return orm_mapper.list_to_dto(objs=rows, dto_cls=SubTag)

    async def get_tag_list_by_category(self, data_category: str) -> dict:
        """根据数据分类获取对应的一二级标签列表"""
        tags = {tag.id: tag for tag in await self.rep.list_all(TagDB)}
        subs = await self.rep.list_sub_tags_by_category(data_category)
        return {
            "data": [
                {
                    "tag_id": sub.tag_id,
                    "tag_name": tags[sub.tag_id].name,
                    "sub_tag_id": sub.id,
                    "sub_tag_name": sub.name,
                    "data_category": sub.data_category,
                }
                for sub in subs
            ]
        }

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
        current = await self.rep.get_by_id(model, id)
        if not current:
            return
        neighbor = await self.rep.find_neighbor(model, current, direction)
        if not neighbor:
            return
        await self.rep.swap_sorts(model, current, neighbor)
