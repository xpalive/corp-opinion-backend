# company_repository.py

from sqlalchemy import CursorResult, bindparam, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.company.company_model import CompanyDB
from backend.app.company.company_schema import CompanyQueryParam
from backend.common.pagination import PaginationParam


class CompanyRepository:
    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def get_by_id(self, id: int) -> CompanyDB | None:
        stmt = select(CompanyDB).where(CompanyDB.id == id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def add(self, **values) -> CompanyDB:
        obj = CompanyDB(**values)
        self.dbtrans.add(obj)
        await self.dbtrans.commit()
        return obj

    async def update(self, id: int, **values) -> None:
        try:
            await self.dbtrans.execute(
                update(CompanyDB).where(CompanyDB.id == id).values(**values)
            )
            await self.dbtrans.commit()
        except IntegrityError as e:
            # 唯一索引 uq_company_code_owner (company_credit_code, data_owner) 冲突
            await self.dbtrans.rollback()
            raise ValueError(
                "数据重复：目标数据归属下已存在相同统一社会信用代码的企业"
            ) from e

    async def del_company(self, id: int) -> int:
        stmt = delete(CompanyDB).where(CompanyDB.id == id)
        res = await self.dbtrans.execute(stmt)
        # 收窄类型
        if isinstance(res, CursorResult):
            return res.rowcount
        return 0

    async def del_companies(self, ids: list[int]) -> int:
        if not ids:
            return 0
        stmt = delete(CompanyDB).where(CompanyDB.id.in_(ids))
        await self.dbtrans.execute(stmt)
        await self.dbtrans.commit()
        return len(ids)

    async def paginated(
        self, query: CompanyQueryParam, page_info: PaginationParam
    ) -> list[CompanyDB]:
        stmt = select(CompanyDB).offset(page_info.offset).limit(page_info.limit)
        params = {}
        stmt = self.build_filter(query, stmt, params)

        res = await self.db.execute(stmt, params)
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

        return (await self.db.execute(stmt, params)).scalar_one()

    async def list_all(self, query: CompanyQueryParam | None = None) -> list[CompanyDB]:
        stmt = select(CompanyDB)
        params = {}
        stmt = self.build_filter(query, stmt, params)

        res = await self.db.execute(stmt, params)
        return res.scalars().all()

    async def insertValues(self, data_list: list[dict], data_owner: str):
        base_default = {"data_owner": data_owner}
        entities = [CompanyDB(**{**base_default, **row}) for row in data_list]
        self.dbtrans.add_all(entities)

        await self.dbtrans.commit()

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
            },
        )

        await self.dbtrans.execute(stmt)
        await self.dbtrans.commit()
