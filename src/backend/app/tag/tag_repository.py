from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.tag.tag_model import SubTagDB, TagDB


class TagRepository:
    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def list_all(self, model: type[TagDB] | type[SubTagDB]):
        stmt = select(model).order_by(model.sort, model.id)
        return list((await self.db.execute(stmt)).scalars().all())

    async def list_categories(self) -> list[str]:
        stmt = select(TagDB.data_category).union(
            select(SubTagDB.data_category)
        ).order_by(TagDB.data_category)
        rows = (await self.db.execute(stmt)).scalars().all()
        return [category for category in rows if category]

    async def list_sub_tags_by_category(self, data_category: str) -> list[SubTagDB]:
        stmt = (
            select(SubTagDB)
            .where(SubTagDB.data_category == data_category)
            .order_by(SubTagDB.tag_id, SubTagDB.sort, SubTagDB.id)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def add(self, model: type[TagDB] | type[SubTagDB], **values):
        obj = model(**values)
        self.dbtrans.add(obj)
        await self.dbtrans.commit()
        return obj

    async def save_sorts(self, model: type[TagDB] | type[SubTagDB], rows: list) -> None:
        # 同层标签按当前顺序重新编号，避免排序值重复导致移动无效
        payload = [{"id": row.id, "sort": index} for index, row in enumerate(rows)]
        await self.dbtrans.execute(update(model), payload)
        await self.dbtrans.commit()

    async def update(
        self,
        model: type[TagDB] | type[SubTagDB],
        id: int,
        name: str,
        data_category: str,
    ) -> None:
        await self.dbtrans.execute(
            update(model)
            .where(model.id == id)
            .values(name=name, data_category=data_category)
        )
        await self.dbtrans.commit()

    async def delete_tag(self, id: int) -> None:
        # 删除大标签时一并删除其下的小标签
        await self.dbtrans.execute(delete(SubTagDB).where(SubTagDB.tag_id == id))
        await self.dbtrans.execute(delete(TagDB).where(TagDB.id == id))
        await self.dbtrans.commit()

    async def delete_sub_tag(self, id: int) -> None:
        await self.dbtrans.execute(delete(SubTagDB).where(SubTagDB.id == id))
        await self.dbtrans.commit()
