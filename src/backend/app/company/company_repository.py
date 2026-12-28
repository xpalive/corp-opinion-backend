# company_repository.py

from sqlalchemy import CursorResult, bindparam, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.company.company_model import CompanyDB
from backend.app.company.company_schema import CompanyQueryParam
from backend.common.pagination import PaginationParam


class CompanyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, id: int) -> CompanyDB | None:
        stmt = select(CompanyDB).where(CompanyDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> CompanyDB:
        obj = CompanyDB(**values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def update(self, id: int, **values) -> None:
        await self.session.execute(
            update(CompanyDB)
            .where(CompanyDB.id == id)
            .values(**values, update_time=func.now())
        )

    async def update_name_by_credit_code(
        self, company_credit_code: str, company_name: str
    ) -> int:
        stmt = (
            update(CompanyDB)
            .where(CompanyDB.company_credit_code == company_credit_code)
            .values(company_name=company_name, update_time=func.now())
        )
        res = await self.session.execute(stmt)
        if isinstance(res, CursorResult):
            return res.rowcount
        return 0

    async def del_company(self, id: int) -> int:
        stmt = delete(CompanyDB).where(CompanyDB.id == id)
        res = await self.session.execute(stmt)
        # 收窄类型
        if isinstance(res, CursorResult):
            return res.rowcount
        return 0

    async def del_companies(self, ids: list[int]) -> int:
        if not ids:
            return 0
        stmt = delete(CompanyDB).where(CompanyDB.id.in_(ids))
        await self.session.execute(stmt)
        return len(ids)

    async def paginated(
        self, query: CompanyQueryParam, page_info: PaginationParam
    ) -> list[CompanyDB]:
        stmt = select(CompanyDB)
        params = {}
        stmt = self.build_filter(query, stmt, params)
        stmt = (
            stmt.order_by(CompanyDB.priority.asc(), CompanyDB.id.asc())
            .offset(page_info.offset)
            .limit(page_info.limit)
        )

        res = await self.session.execute(stmt, params)
        return res.scalars().all()

    def build_filter(self, query, stmt, params):
        if query:
            if query.company_name:
                stmt = stmt.where(
                    CompanyDB.company_name.like(bindparam("company_name"))
                )
                params["company_name"] = f"%{query.company_name}%"
            if query.data_owner:
                stmt = stmt.where(CompanyDB.data_owner == (bindparam("data_owner")))
                params["data_owner"] = query.data_owner
        return stmt

    async def count(self, query: CompanyQueryParam) -> int:
        stmt = select(func.count()).select_from(CompanyDB)
        params = {}
        stmt = self.build_filter(query, stmt, params)

        return (await self.session.execute(stmt, params)).scalar_one()

    async def list_all(self, query: CompanyQueryParam | None = None) -> list[CompanyDB]:
        stmt = select(CompanyDB)
        params = {}
        stmt = self.build_filter(query, stmt, params)
        stmt = stmt.order_by(CompanyDB.priority.asc(), CompanyDB.id.asc())

        res = await self.session.execute(stmt, params)
        return res.scalars().all()

    async def onConflictDoUpdateValues(self, data_list: list[dict], data_owner: str):
        base_default = {"data_owner": data_owner}
        payloads = []
        for row in data_list:
            payload = {**base_default, **row}
            payloads.append(payload)
        stmt = insert(CompanyDB).values(payloads)
        stmt = stmt.on_conflict_do_update(
            index_elements=["company_credit_code", "data_owner"],
            set_={
                "company_name": stmt.excluded.company_name,
                "priority": stmt.excluded.priority,
                "update_time": func.now(),
            },
        )

        await self.session.execute(stmt)
