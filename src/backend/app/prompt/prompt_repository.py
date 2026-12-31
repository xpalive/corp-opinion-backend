from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.prompt.prompt_model import PromptDB
from backend.common.pagination import PaginationParam


class PromptRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def paginated(
        self, page_info: PaginationParam, name: str | None = None
    ) -> list[PromptDB]:
        stmt = select(PromptDB)
        if name:
            stmt = stmt.where(PromptDB.name.like(f"%{name}%"))
        stmt = (
            stmt.order_by(PromptDB.sort, PromptDB.id)
            .offset(page_info.offset)
            .limit(page_info.limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def count(self, name: str | None = None) -> int:
        stmt = select(func.count()).select_from(PromptDB)
        if name:
            stmt = stmt.where(PromptDB.name.like(f"%{name}%"))
        return (await self.session.execute(stmt)).scalar_one()

    async def list_by_owner(self, data_owner: str) -> list[PromptDB]:
        stmt = (
            select(PromptDB)
            .where(
                or_(PromptDB.data_owner == data_owner, PromptDB.data_owner.is_(None))
            )
            .order_by(PromptDB.sort, PromptDB.id)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_id(self, id: int) -> PromptDB | None:
        stmt = select(PromptDB).where(PromptDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def find_neighbor(self, current: PromptDB, direction: str) -> PromptDB | None:
        stmt = select(PromptDB)
        if direction == "up":
            stmt = stmt.where(PromptDB.sort < current.sort).order_by(
                PromptDB.sort.desc(), PromptDB.id.desc()
            )
        else:
            stmt = stmt.where(PromptDB.sort > current.sort).order_by(
                PromptDB.sort.asc(), PromptDB.id.asc()
            )
        return (await self.session.execute(stmt.limit(1))).scalar_one_or_none()

    async def swap_sorts(self, first: PromptDB, second: PromptDB) -> None:
        # 先缓存原始排序值，避免第一条 update 同步 ORM 对象后导致交换失效
        first_sort, second_sort = first.sort, second.sort
        await self.session.execute(
            update(PromptDB).where(PromptDB.id == first.id).values(sort=second_sort)
        )
        await self.session.execute(
            update(PromptDB).where(PromptDB.id == second.id).values(sort=first_sort)
        )

    async def max_sort(self) -> int:
        stmt = select(func.max(PromptDB.sort))
        value = (await self.session.execute(stmt)).scalar_one_or_none()
        return value if value is not None else -1

    async def add(self, **values) -> PromptDB:
        obj = PromptDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(PromptDB).where(PromptDB.id == id).values(**values)
        )

    async def delete(self, id: int) -> None:
        await self.session.execute(delete(PromptDB).where(PromptDB.id == id))
