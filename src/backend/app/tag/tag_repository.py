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

    async def get_by_id(
        self, model: type[TagDB] | type[SubTagDB], id: int
    ) -> TagDB | SubTagDB | None:
        stmt = select(model).where(model.id == id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def find_neighbor(
        self,
        model: type[TagDB] | type[SubTagDB],
        current: TagDB | SubTagDB,
        direction: str,
    ) -> TagDB | SubTagDB | None:
        stmt = select(model)
        if model is SubTagDB:
            # 二级标签只在所属一级标签内排序
            stmt = stmt.where(SubTagDB.tag_id == current.tag_id)
        if direction == "up":
            stmt = stmt.where(model.sort < current.sort).order_by(
                model.sort.desc(), model.id.desc()
            )
        else:
            stmt = stmt.where(model.sort > current.sort).order_by(
                model.sort.asc(), model.id.asc()
            )
        return (await self.db.execute(stmt.limit(1))).scalar_one_or_none()

    async def swap_sorts(
        self, model: type[TagDB] | type[SubTagDB], first, second
    ) -> None:
        await self.dbtrans.execute(
            update(model).where(model.id == first.id).values(sort=second.sort)
        )
        await self.dbtrans.execute(
            update(model).where(model.id == second.id).values(sort=first.sort)
        )
        await self.dbtrans.commit()

    async def add(self, model: type[TagDB] | type[SubTagDB], **values):
        obj = model(**values)
        self.dbtrans.add(obj)
        await self.dbtrans.commit()
        return obj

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
