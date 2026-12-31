from collections import defaultdict
from io import BytesIO
from typing import Literal

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.tag.tag_model import SubTag, SubTagDB, Tag, TagDB
from backend.app.tag.tag_repository import TagRepository
from backend.utils.utils import orm_mapper

TAG_IMPORT_COLUMNS = ["数据分类", "一级标签", "二级标签"]


def _next_sort(rows: list) -> int:
    """取同层标签的最大排序值 +1，新增的排在末尾"""
    return max((row.sort for row in rows), default=-1) + 1


class TagService:
    async def tree(
        self, db: AsyncSession, data_category: str | None = None
    ) -> list[Tag]:
        rep = TagRepository(db)
        tags = await rep.list_all(TagDB)
        subs = await rep.list_all(SubTagDB)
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

    async def list_categories(self, db: AsyncSession) -> list[str]:
        return await TagRepository(db).list_categories()

    async def list_sub_tags_by_category(
        self, db: AsyncSession, data_category: str
    ) -> list[SubTag]:
        rows = await TagRepository(db).list_sub_tags_by_category(data_category)
        return orm_mapper.list_to_dto(objs=rows, dto_cls=SubTag)

    async def get_tag_list_by_category(
        self, db: AsyncSession, data_category: str
    ) -> dict:
        """根据数据分类获取对应的一二级标签列表"""
        rep = TagRepository(db)
        tags = {tag.id: tag for tag in await rep.list_all(TagDB)}
        subs = await rep.list_sub_tags_by_category(data_category)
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

    def parse_tag_excel(self, file: UploadFile) -> list[dict]:
        if not file.filename or not file.filename.lower().endswith(".xlsx"):
            raise ValueError("仅支持 .xlsx 文件")
        content = file.file.read()
        df = pd.read_excel(
            BytesIO(content), dtype=str, keep_default_na=False
        )
        if not all(col in df.columns for col in TAG_IMPORT_COLUMNS):
            raise ValueError("Excel 表头必须包含：数据分类、一级标签、二级标签")
        df = df[TAG_IMPORT_COLUMNS].copy()
        for col in TAG_IMPORT_COLUMNS:
            df[col] = df[col].astype(str).str.strip()
        df = df[(df["数据分类"] != "") & (df["一级标签"] != "")]
        df = df.drop_duplicates(subset=TAG_IMPORT_COLUMNS, keep="first")
        return df.to_dict("records")

    async def import_tags(self, db: AsyncSession, rows: list[dict]) -> int:
        """按 数据分类、一级标签、二级标签 去重导入，返回新增数量"""
        rep = TagRepository(db)
        tags = await rep.list_all(TagDB)
        tag_map = {(tag.data_category, tag.name): tag for tag in tags}
        subs = await rep.list_all(SubTagDB)
        sub_map = {(sub.tag_id, sub.name): sub for sub in subs}
        next_tag_sort = _next_sort(tags)
        sub_next_sort: dict[int, int] = {}
        for sub in subs:
            sub_next_sort[sub.tag_id] = max(
                sub_next_sort.get(sub.tag_id, -1), sub.sort
            )
        created = 0
        for row in rows:
            data_category = row["数据分类"]
            tag_name = row["一级标签"]
            sub_name = row["二级标签"]
            tag_key = (data_category, tag_name)
            tag = tag_map.get(tag_key)
            if not tag:
                tag = await rep.add(
                    TagDB,
                    name=tag_name,
                    data_category=data_category,
                    sort=next_tag_sort,
                )
                next_tag_sort += 1
                tag_map[tag_key] = tag
                created += 1
            if sub_name and (tag.id, sub_name) not in sub_map:
                next_sort = sub_next_sort.get(tag.id, -1) + 1
                sub = await rep.add(
                    SubTagDB,
                    tag_id=tag.id,
                    name=sub_name,
                    data_category=data_category,
                    sort=next_sort,
                )
                sub_next_sort[tag.id] = next_sort
                sub_map[(tag.id, sub_name)] = sub
                created += 1
        return created

    def generate_tag_template(self) -> BytesIO:
        df = pd.DataFrame(
            [
                ["制造业产能监控", "企业迁移", "产能转移"],
                ["制造业产能监控", "企业迁移", "新设子公司"],
                ["风险金融平台", "风险提示", "经营异常"],
            ],
            columns=TAG_IMPORT_COLUMNS,
        )
        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="标签导入模版")
            sheet = writer.sheets["标签导入模版"]
            for index, width in enumerate([24, 18, 18], start=1):
                sheet.column_dimensions[chr(ord("A") + index - 1)].width = width
        output.seek(0)
        return output

    async def create_tag(
        self, db: AsyncSession, name: str, data_category: str
    ) -> int:
        rep = TagRepository(db)
        rows = await rep.list_all(TagDB)
        obj = await rep.add(
            TagDB, name=name, data_category=data_category, sort=_next_sort(rows)
        )
        return obj.id

    async def create_sub_tag(
        self, db: AsyncSession, tag_id: int, name: str, data_category: str
    ) -> int:
        rep = TagRepository(db)
        rows = [
            row
            for row in await rep.list_all(SubTagDB)
            if row.tag_id == tag_id
        ]
        obj = await rep.add(
            SubTagDB,
            tag_id=tag_id,
            name=name,
            data_category=data_category,
            sort=_next_sort(rows),
        )
        return obj.id

    async def update_tag(
        self, db: AsyncSession, id: int, name: str, data_category: str
    ) -> None:
        await TagRepository(db).update(TagDB, id, name, data_category)

    async def update_sub_tag(
        self, db: AsyncSession, id: int, name: str, data_category: str
    ) -> None:
        await TagRepository(db).update(SubTagDB, id, name, data_category)

    async def delete_tag(self, db: AsyncSession, id: int) -> None:
        await TagRepository(db).delete_tag(id)

    async def delete_sub_tag(self, db: AsyncSession, id: int) -> None:
        await TagRepository(db).delete_sub_tag(id)

    async def move(
        self,
        db: AsyncSession,
        kind: Literal["tag", "sub"],
        id: int,
        direction: Literal["up", "down"],
    ) -> None:
        model = TagDB if kind == "tag" else SubTagDB
        rep = TagRepository(db)
        current = await rep.get_by_id(model, id)
        if not current:
            return
        neighbor = await rep.find_neighbor(model, current, direction)
        if not neighbor:
            return
        await rep.swap_sorts(model, current, neighbor)
