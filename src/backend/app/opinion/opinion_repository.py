from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.pagination import PaginationParam


class CompanyOpinionRepository:
    """企业舆情查询与删除（所有供应商共用 opinion_result / opinion_result_detail 表）"""

    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def paginated(
        self, data_owner: str, ai_provider: str, page_info: PaginationParam
    ) -> list[dict]:
        stmt = text("""
            SELECT id, company_id, company_name, company_credit_code,
                   data_owner, ai_provider, search_time, next_update_time
            FROM opinion_result
            WHERE data_owner = :data_owner AND ai_provider = :ai_provider
            ORDER BY search_time DESC, id DESC
            LIMIT :limit OFFSET :offset
        """)
        rows = (
            await self.db.execute(
                stmt,
                {
                    "data_owner": data_owner,
                    "ai_provider": ai_provider,
                    "limit": page_info.limit,
                    "offset": page_info.offset,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    async def count(self, data_owner: str, ai_provider: str) -> int:
        stmt = text("""
            SELECT COUNT(*)
            FROM opinion_result
            WHERE data_owner = :data_owner AND ai_provider = :ai_provider
        """)
        return (
            await self.db.execute(
                stmt, {"data_owner": data_owner, "ai_provider": ai_provider}
            )
        ).scalar_one()

    async def get_result(self, id: int) -> dict | None:
        stmt = text("SELECT * FROM opinion_result WHERE id = :id")
        row = (await self.db.execute(stmt, {"id": id})).mappings().first()
        return dict(row) if row else None

    async def get_result_by_company(
        self,
        company_credit_code: str,
        data_owner: str,
        ai_provider: str,
    ) -> dict | None:
        stmt = text("""
            SELECT * FROM opinion_result
            WHERE company_credit_code = :company_credit_code
              AND data_owner = :data_owner
              AND ai_provider = :ai_provider
        """)
        row = (
            await self.db.execute(
                stmt,
                {
                    "company_credit_code": company_credit_code,
                    "data_owner": data_owner,
                    "ai_provider": ai_provider,
                },
            )
        ).mappings().first()
        return dict(row) if row else None

    async def list_details(self, result_id: int) -> list[dict]:
        stmt = text("""
            SELECT * FROM opinion_result_detail
            WHERE result_id = :result_id
            ORDER BY id
        """)
        rows = (
            await self.db.execute(stmt, {"result_id": result_id})
        ).mappings().all()
        return [dict(row) for row in rows]

    async def delete_result(self, id: int) -> None:
        await self.dbtrans.execute(
            text("DELETE FROM opinion_result_detail WHERE result_id = :id"),
            {"id": id},
        )
        await self.dbtrans.execute(
            text("DELETE FROM opinion_result WHERE id = :id"), {"id": id}
        )
        await self.dbtrans.commit()
