from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.opinion.opinion_schema import OpinionDetailQueryParam
from backend.common.pagination import PaginationParam


class CompanyOpinionRepository:
    """企业舆情结果/详情表数据访问（无状态，会话与事务由 Service 层管理）"""

    async def paginated(
        self,
        session: AsyncSession,
        data_owner: str,
        ai_provider: str,
        page_info: PaginationParam,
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
            await session.execute(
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

    async def count(
        self, session: AsyncSession, data_owner: str, ai_provider: str
    ) -> int:
        stmt = text("""
            SELECT COUNT(*)
            FROM opinion_result
            WHERE data_owner = :data_owner AND ai_provider = :ai_provider
        """)
        return (
            await session.execute(
                stmt, {"data_owner": data_owner, "ai_provider": ai_provider}
            )
        ).scalar_one()

    @staticmethod
    def _detail_filter(query: OpinionDetailQueryParam) -> tuple[str, dict]:
        conditions = ["r.data_owner = :data_owner", "r.ai_provider = :ai_provider"]
        params: dict = {
            "data_owner": query.data_owner,
            "ai_provider": query.ai_provider,
        }
        if query.company_name:
            conditions.append("r.company_name LIKE :company_name")
            params["company_name"] = f"%{query.company_name}%"
        if query.company_credit_code:
            conditions.append("r.company_credit_code = :company_credit_code")
            params["company_credit_code"] = query.company_credit_code
        if query.search_time_start:
            conditions.append("r.search_time >= :search_time_start")
            params["search_time_start"] = query.search_time_start
        if query.search_time_end:
            conditions.append("r.search_time <= :search_time_end")
            params["search_time_end"] = query.search_time_end
        if query.process_status:
            status_keys: list[str] = []
            for index, status in enumerate(query.process_status):
                key = f"process_status_{index}"
                status_keys.append(f":{key}")
                params[key] = status
            conditions.append(f"d.process_status IN ({', '.join(status_keys)})")
        return " AND ".join(conditions), params

    async def paginated_details(
        self,
        session: AsyncSession,
        query: OpinionDetailQueryParam,
        page_info: PaginationParam,
    ) -> list[dict]:
        where, params = self._detail_filter(query)
        stmt = text(f"""
            SELECT d.id, d.result_id,
                   r.company_name, r.company_credit_code, r.data_owner, r.ai_provider,
                   r.search_time, r.next_update_time, r.data_category, r.prompt_id,
                   d.url, d.title, d.tag_count, d.analysis_result, d.process_status
            FROM opinion_result r
            INNER JOIN opinion_result_detail d ON d.result_id = r.id
            WHERE {where}
            ORDER BY r.search_time DESC, r.id DESC, d.id ASC
            LIMIT :limit OFFSET :offset
        """)
        params["limit"] = page_info.limit
        params["offset"] = page_info.offset
        rows = (await session.execute(stmt, params)).mappings().all()
        return [dict(row) for row in rows]

    async def count_details(
        self, session: AsyncSession, query: OpinionDetailQueryParam
    ) -> int:
        where, params = self._detail_filter(query)
        stmt = text(f"""
            SELECT COUNT(*)
            FROM opinion_result r
            INNER JOIN opinion_result_detail d ON d.result_id = r.id
            WHERE {where}
        """)
        return (await session.execute(stmt, params)).scalar_one()

    async def list_details_for_export(
        self, session: AsyncSession, query: OpinionDetailQueryParam
    ) -> list[dict]:
        where, params = self._detail_filter(query)
        stmt = text(f"""
            SELECT
              r.company_name,
              r.company_credit_code,
              r.search_time,
              d.title,
              d.url,
              d.tag_count,
              d.analysis_result,
              d.process_status,
              COALESCE(
                STRING_AGG(t.tag_name || '-' || t.sub_tag_name, ',' ORDER BY t.id),
                ''
              ) AS tags
            FROM opinion_result r
            INNER JOIN opinion_result_detail d ON d.result_id = r.id
            LEFT JOIN opinion_result_detail_tag t ON t.detail_id = d.id
            WHERE {where}
            GROUP BY d.id, r.id
            ORDER BY r.search_time DESC, r.id DESC, d.id ASC
        """)
        rows = (await session.execute(stmt, params)).mappings().all()
        return [dict(row) for row in rows]

    async def get_result(self, session: AsyncSession, id: int) -> dict | None:
        stmt = text("SELECT * FROM opinion_result WHERE id = :id")
        row = (await session.execute(stmt, {"id": id})).mappings().first()
        return dict(row) if row else None

    async def get_result_by_company(
        self,
        session: AsyncSession,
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
            await session.execute(
                stmt,
                {
                    "company_credit_code": company_credit_code,
                    "data_owner": data_owner,
                    "ai_provider": ai_provider,
                },
            )
        ).mappings().first()
        return dict(row) if row else None

    async def get_detail(self, session: AsyncSession, id: int) -> dict | None:
        stmt = text(
            "SELECT id, tag_count, version FROM opinion_result_detail WHERE id = :id"
        )
        row = (await session.execute(stmt, {"id": id})).mappings().first()
        return dict(row) if row else None

    async def get_detail_analysis_info(
        self, session: AsyncSession, detail_id: int
    ) -> dict | None:
        stmt = text("""
            SELECT d.id, d.url, d.title, d.analysis_result, d.process_status, d.version,
                   r.company_name, r.company_credit_code, r.data_category, r.ai_provider
            FROM opinion_result_detail d
            INNER JOIN opinion_result r ON r.id = d.result_id
            WHERE d.id = :detail_id
        """)
        row = (
            await session.execute(stmt, {"detail_id": detail_id})
        ).mappings().first()
        return dict(row) if row else None

    async def update_detail_analysis_result(
        self,
        session: AsyncSession,
        detail_id: int,
        version: int,
        analysis_result: str,
    ) -> bool:
        """乐观锁回写 AI 分析结果并置为 AI 处理状态，返回是否更新成功"""
        stmt = text("""
            UPDATE opinion_result_detail
            SET analysis_result = :analysis_result,
                process_status = 1,
                version = version + 1
            WHERE id = :detail_id AND version = :version
              AND process_status IN (0, 1)
            RETURNING id
        """)
        row = (
            await session.execute(
                stmt,
                {
                    "detail_id": detail_id,
                    "version": version,
                    "analysis_result": analysis_result,
                },
            )
        ).mappings().first()
        return row is not None

    async def update_detail_tag_count(
        self,
        session: AsyncSession,
        id: int,
        version: int,
        delta: int,
        process_status: int | None = None,
    ) -> bool:
        """乐观锁更新详情标签数，可选同步处理状态，返回是否更新成功"""
        stmt = text("""
            UPDATE opinion_result_detail
            SET tag_count = tag_count + :delta,
                version = version + 1,
                process_status = COALESCE(:process_status, process_status)
            WHERE id = :id AND version = :version
            RETURNING id
        """)
        row = (
            await session.execute(
                stmt,
                {
                    "id": id,
                    "version": version,
                    "delta": delta,
                    "process_status": process_status,
                },
            )
        ).mappings().first()
        return row is not None

    async def update_detail_status(
        self, session: AsyncSession, ids: list[int], process_status: int
    ) -> None:
        stmt = text("""
            UPDATE opinion_result_detail
            SET process_status = :process_status, version = version + 1
            WHERE id IN :ids
        """).bindparams(bindparam("ids", expanding=True))
        await session.execute(
            stmt, {"ids": ids, "process_status": process_status}
        )

    async def list_details(self, session: AsyncSession, result_id: int) -> list[dict]:
        stmt = text("""
            SELECT * FROM opinion_result_detail
            WHERE result_id = :result_id
            ORDER BY id
        """)
        rows = (
            await session.execute(stmt, {"result_id": result_id})
        ).mappings().all()
        return [dict(row) for row in rows]

    async def delete_result(self, session: AsyncSession, id: int) -> None:
        await session.execute(
            text("DELETE FROM opinion_result_detail WHERE result_id = :id"),
            {"id": id},
        )
        await session.execute(
            text("DELETE FROM opinion_result WHERE id = :id"), {"id": id}
        )
