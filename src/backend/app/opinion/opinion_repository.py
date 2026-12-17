from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.common.pagination import PaginationParam


class CompanyOpinionRepository:
    """企业舆情查询与删除，结果表由供应商常量映射决定"""

    def __init__(self, db: AsyncSession, dbtrans: AsyncSession):
        self.db = db
        self.dbtrans = dbtrans

    async def paginated(
        self, result_table: str, data_owner: str, page_info: PaginationParam
    ) -> list[dict]:
        stmt = text(f"""
            SELECT r.id, r.company_id, r.company_name, r.company_credit_code,
                   r.data_owner, r.ai_provider, r.search_time, r.next_update_time
            FROM {result_table} r
            INNER JOIN company c ON c.id = r.company_id
            WHERE c.data_owner = :data_owner
            ORDER BY r.search_time DESC, r.id DESC
            LIMIT :limit OFFSET :offset
        """)
        rows = (
            await self.db.execute(
                stmt,
                {
                    "data_owner": data_owner,
                    "limit": page_info.limit,
                    "offset": page_info.offset,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    async def count(self, result_table: str, data_owner: str) -> int:
        stmt = text(f"""
            SELECT COUNT(*)
            FROM {result_table} r
            INNER JOIN company c ON c.id = r.company_id
            WHERE c.data_owner = :data_owner
        """)
        return (await self.db.execute(stmt, {"data_owner": data_owner})).scalar_one()

    async def get_result(self, result_table: str, id: int) -> dict | None:
        stmt = text(f"SELECT * FROM {result_table} WHERE id = :id")
        row = (await self.db.execute(stmt, {"id": id})).mappings().first()
        return dict(row) if row else None

    async def get_result_by_company(
        self,
        company_credit_code: str,
        data_owner: str,
        ai_provider: str,
        *,
        result_table: str,
    ) -> dict | None:
        stmt = text(f"""
            SELECT * FROM {result_table}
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

    async def list_details(
        self, detail_table: str, company_credit_code: str, data_owner: str
    ) -> list[dict]:
        stmt = text(f"""
            SELECT * FROM {detail_table}
            WHERE company_credit_code = :company_credit_code
              AND data_owner = :data_owner
            ORDER BY id
        """)
        rows = (
            await self.db.execute(
                stmt,
                {"company_credit_code": company_credit_code, "data_owner": data_owner},
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    async def delete_result(
        self, result_table: str, detail_table: str, id: int
    ) -> None:
        # 先按结果表的信用代码 + 数据归属删除详情，再删除结果
        stmt = text(
            f"SELECT company_credit_code, data_owner FROM {result_table} WHERE id = :id"
        )
        row = (await self.dbtrans.execute(stmt, {"id": id})).mappings().first()
        if not row:
            return
        await self.dbtrans.execute(
            text(
                f"DELETE FROM {detail_table} "
                "WHERE company_credit_code = :company_credit_code AND data_owner = :data_owner"
            ),
            {
                "company_credit_code": row["company_credit_code"],
                "data_owner": row["data_owner"],
            },
        )
        await self.dbtrans.execute(
            text(f"DELETE FROM {result_table} WHERE id = :id"), {"id": id}
        )
        await self.dbtrans.commit()
