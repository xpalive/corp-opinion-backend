# company_repository.py
from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.company.company_model import Company, CompanyDB
from backend.app.company.company_schema import CompanyQueryParam
from backend.common.pagination import PaginationParam
from backend.database.db import get_db


class CompanyRepository:
    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def get_by_id(self, id: int) -> CompanyDB | None:
        stmt = select(CompanyDB).where(CompanyDB.id == id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def paginated(self, query: CompanyQueryParam, page_info: PaginationParam) -> list[CompanyDB]:
        stmt = (
            select(CompanyDB)
            .offset(page_info.offset)
            .limit(page_info.limit)
        )
        params = {}
        if query.company_name:
            stmt = stmt.where(CompanyDB.company_name.like(":kw"))
            params["kw"] = f"%{query.company_name}%"
        
        res = await self.db.execute(stmt, params)
        return res.scalars().all()
    
    
    async def list_all(self, kw: str) -> list[CompanyDB]:
        stmt = (
            select(CompanyDB)
            .where(CompanyDB.company_name.like(":company_name"))
        )
        res = await self.db.execute(stmt, {"company_name": f"%{kw}%"})
        return res.scalars().all()
    

    async def count(self, kw: str) -> int:
        stmt = (
            select(func.count())
            .select_from(CompanyDB)
            .where(CompanyDB.company_name.like(":company_name"))
        )
        return (await self.db.execute(stmt, {"company_name": f"%{kw}%"})).scalar_one()

    async def insertValues(self, data_list: list[dict], data_owner: str):
        base_default = {"data_owner": data_owner}
        entities = [CompanyDB(**{**base_default, **row}) for row in data_list]
        self.dbtrans.add_all(entities)
        
        await self.dbtrans.commit()

    async def onConflictDoUpdateValues(self, data_list: list[dict], data_owner: str):       
        base_default = {"data_owner":data_owner}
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