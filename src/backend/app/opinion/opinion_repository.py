from sqlalchemy import bindparam, delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.opinion.opinion_model import (
    OpinionResultDB,
    OpinionResultDetailDB,
    ProcessStatus,
)
from backend.app.opinion.opinion_schema import (
    OpinionDetailQueryParam,
    OpinionQueryParam,
)
from backend.common.pagination import PaginationParam


class CompanyOpinionRepository:
    """企业舆情结果/详情表数据访问（不管理事务，事务由 Service 层负责）"""

    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _result_filter(query: OpinionQueryParam) -> tuple[str, dict]:
        conditions = ["data_owner = :data_owner", "ai_provider = :ai_provider"]
        params: dict = {
            "data_owner": query.data_owner,
            "ai_provider": query.ai_provider,
        }
        if query.company_name:
            conditions.append("company_name LIKE :company_name")
            params["company_name"] = f"%{query.company_name}%"
        if query.company_credit_code:
            conditions.append("company_credit_code = :company_credit_code")
            params["company_credit_code"] = query.company_credit_code
        if query.search_time_start:
            conditions.append("search_time >= :search_time_start")
            params["search_time_start"] = query.search_time_start
        if query.search_time_end:
            conditions.append("search_time <= :search_time_end")
            params["search_time_end"] = query.search_time_end
        return " AND ".join(conditions), params

    async def paginated(
        self,
        query: OpinionQueryParam,
        page_info: PaginationParam,
    ) -> list[dict]:
        where, params = self._result_filter(query)
        stmt = text(f"""
            SELECT id, company_id, company_name, company_credit_code,
                   data_owner, ai_provider, search_time, next_update_time
            FROM opinion_result
            WHERE {where}
            ORDER BY id ASC
            LIMIT :limit OFFSET :offset
        """)
        params["limit"] = page_info.limit
        params["offset"] = page_info.offset
        rows = (await self.session.execute(stmt, params)).mappings().all()
        return [dict(row) for row in rows]

    async def count(self, query: OpinionQueryParam) -> int:
        where, params = self._result_filter(query)
        stmt = text(f"""
            SELECT COUNT(*)
            FROM opinion_result
            WHERE {where}
        """)
        return (await self.session.execute(stmt, params)).scalar_one()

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
            # 状态值为 Pydantic 校验过的整数，直接以数字拼接比较
            status_values = ", ".join(str(int(s)) for s in query.process_status)
            conditions.append(f"d.process_status IN ({status_values})")
        if query.has_tag is True:
            conditions.append("d.tag_count > 0")
        elif query.has_tag is False:
            conditions.append("d.tag_count = 0")
        if query.analysis_time_start:
            conditions.append("d.analysis_time >= CAST(:analysis_time_start AS date)")
            params["analysis_time_start"] = query.analysis_time_start
        if query.analysis_time_end:
            conditions.append(
                "d.analysis_time < CAST(:analysis_time_end AS date) + INTERVAL '1 day'"
            )
            params["analysis_time_end"] = query.analysis_time_end
        return " AND ".join(conditions), params

    async def paginated_details(
        self,
        query: OpinionDetailQueryParam,
        page_info: PaginationParam,
    ) -> list[dict]:
        where, params = self._detail_filter(query)
        if query.analysis_time_sort == "asc":
            order_by = "d.analysis_time ASC NULLS LAST, r.id ASC, d.id ASC"
        elif query.analysis_time_sort == "desc":
            order_by = "d.analysis_time DESC NULLS LAST, r.id ASC, d.id ASC"
        else:
            order_by = "r.id ASC, d.id ASC"
        stmt = text(f"""
            SELECT d.id, d.result_id,
                   r.company_name, r.company_credit_code, r.data_owner, r.ai_provider,
                   r.search_time, r.next_update_time, r.data_category, r.prompt_id,
                   d.url, d.title, d.content, d.tag_count, d.analysis_result,
                   d.create_time, d.analysis_time, d.process_status
            FROM opinion_result r
            INNER JOIN opinion_result_detail d ON d.result_id = r.id
            WHERE {where}
            ORDER BY {order_by}
            LIMIT :limit OFFSET :offset
        """)
        params["limit"] = page_info.limit
        params["offset"] = page_info.offset
        rows = (await self.session.execute(stmt, params)).mappings().all()
        return [dict(row) for row in rows]

    async def count_details(self, query: OpinionDetailQueryParam) -> int:
        where, params = self._detail_filter(query)
        stmt = text(f"""
            SELECT COUNT(*)
            FROM opinion_result r
            INNER JOIN opinion_result_detail d ON d.result_id = r.id
            WHERE {where}
        """)
        return (await self.session.execute(stmt, params)).scalar_one()

    async def detail_stats(self, query: OpinionDetailQueryParam) -> dict:
        where, params = self._detail_filter(query)
        stmt = text(f"""
            SELECT
              COUNT(DISTINCT CASE WHEN d.tag_count > 0 THEN r.company_credit_code END)
                AS tagged_company_count,
              COALESCE(SUM(d.tag_count), 0) AS tag_count
            FROM opinion_result r
            INNER JOIN opinion_result_detail d ON d.result_id = r.id
            WHERE {where}
        """)
        row = (await self.session.execute(stmt, params)).mappings().one()
        return dict(row)

    async def list_details_for_export(
        self, query: OpinionDetailQueryParam
    ) -> list[dict]:
        where, params = self._detail_filter(query)
        stmt = text(f"""
            SELECT
              d.id,
              r.company_name,
              r.company_credit_code,
              r.search_time,
              d.create_time,
              d.analysis_time,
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
        rows = (await self.session.execute(stmt, params)).mappings().all()
        return [dict(row) for row in rows]

    async def get_result(self, id: int) -> OpinionResultDB | None:
        stmt = select(OpinionResultDB).where(OpinionResultDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_result_by_company(
        self,
        company_credit_code: str,
        data_owner: str,
        ai_provider: str,
    ) -> OpinionResultDB | None:
        stmt = select(OpinionResultDB).where(
            OpinionResultDB.company_credit_code == company_credit_code,
            OpinionResultDB.data_owner == data_owner,
            OpinionResultDB.ai_provider == ai_provider,
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_detail(self, id: int) -> OpinionResultDetailDB | None:
        stmt = select(OpinionResultDetailDB).where(OpinionResultDetailDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_detail_analysis_info(self, detail_id: int) -> dict | None:
        stmt = text("""
            SELECT d.id, d.url, d.title, d.analysis_result, d.process_status, d.version,
                   d.tag_count,
                   r.company_name, r.company_credit_code, r.data_category, r.ai_provider,
                   r.data_owner
            FROM opinion_result_detail d
            INNER JOIN opinion_result r ON r.id = d.result_id
            WHERE d.id = :detail_id
        """)
        row = (
            await self.session.execute(stmt, {"detail_id": detail_id})
        ).mappings().first()
        return dict(row) if row else None

    async def update_detail_analysis_result(
        self,
        detail_id: int,
        version: int,
        analysis_result: str,
        content: str | None = None,
    ) -> bool:
        """乐观锁回写 AI 分析结果并置为 AI 处理状态，返回是否更新成功

        传入 content 时同步覆盖详情内容（网页内容整理总结）
        """
        stmt = text(f"""
            UPDATE opinion_result_detail
            SET analysis_result = :analysis_result,
                content = COALESCE(:content, content),
                analysis_time = NOW(),
                process_status = {ProcessStatus.AI_PROCESSED},
                version = version + 1
            WHERE id = :detail_id AND version = :version
              AND process_status IN ({ProcessStatus.UNPROCESSED}, {ProcessStatus.AI_PROCESSED})
            RETURNING id
        """)
        row = (
            await self.session.execute(
                stmt,
                {
                    "detail_id": detail_id,
                    "version": version,
                    "analysis_result": analysis_result,
                    "content": content,
                },
            )
        ).mappings().first()
        return row is not None

    async def update_detail_tag_count(
        self,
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
            await self.session.execute(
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

    async def delete_details(self, ids: list[int]) -> None:
        if not ids:
            return
        await self.session.execute(
            delete(OpinionResultDetailDB).where(OpinionResultDetailDB.id.in_(ids))
        )

    async def update_detail_status(self, ids: list[int], process_status: int) -> None:
        if not ids:
            return
        stmt = text("""
            UPDATE opinion_result_detail
            SET process_status = :process_status, version = version + 1
            WHERE id IN :ids
        """).bindparams(bindparam("ids", expanding=True))
        await self.session.execute(
            stmt, {"ids": ids, "process_status": process_status}
        )

    async def list_details(self, result_id: int) -> list[OpinionResultDetailDB]:
        stmt = (
            select(OpinionResultDetailDB)
            .where(OpinionResultDetailDB.result_id == result_id)
            .order_by(OpinionResultDetailDB.id)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def delete_result(self, id: int) -> None:
        await self.session.execute(
            text("DELETE FROM opinion_result_detail WHERE result_id = :id"),
            {"id": id},
        )
        await self.session.execute(
            text("DELETE FROM opinion_result WHERE id = :id"), {"id": id}
        )

    @staticmethod
    def _detail_update_fields(stmt) -> dict:
        """详情表发生冲突时需要更新的字段"""
        return {
            "content": stmt.excluded.content,
            "date": stmt.excluded.date,
            "icon": stmt.excluded.icon,
            "image": stmt.excluded.image,
            "title": stmt.excluded.title,
            "type": stmt.excluded.type,
            "video": stmt.excluded.video,
            "web_anchor": stmt.excluded.web_anchor,
            "website": stmt.excluded.website,
            "extra": stmt.excluded.extra,
        }

    @staticmethod
    def _unique_details(details: list[dict]) -> list[dict]:
        """同批次按 url 去重，避免同一次搜索的重复引用触发唯一约束冲突"""
        unique_details = []
        seen_urls: set[str] = set()
        for detail in details:
            url = detail.get("url")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            unique_details.append(detail)
        return unique_details

    async def save_search_result(
        self, result: dict, details: list[dict]
    ) -> int:
        """保存搜索结果及详情，调用方事务负责提交/回滚"""
        result_stmt = insert(OpinionResultDB).values(**result)
        result_stmt = result_stmt.on_conflict_do_update(
            index_elements=["company_credit_code", "data_owner", "ai_provider"],
            set_={
                "company_id": result_stmt.excluded.company_id,
                "company_name": result_stmt.excluded.company_name,
                "content": result_stmt.excluded.content,
                "finish_reason": result_stmt.excluded.finish_reason,
                "usage": result_stmt.excluded.usage,
                "search_time": result_stmt.excluded.search_time,
                "next_update_time": result_stmt.excluded.next_update_time,
                "data_category": result_stmt.excluded.data_category,
                "prompt_id": result_stmt.excluded.prompt_id,
            },
        )
        await self.session.execute(result_stmt)

        unique_details = self._unique_details(details)

        id_stmt = select(OpinionResultDB.id).where(
            OpinionResultDB.company_credit_code == result["company_credit_code"],
            OpinionResultDB.data_owner == result["data_owner"],
            OpinionResultDB.ai_provider == result["ai_provider"],
        )
        result_id = (await self.session.execute(id_stmt)).scalar_one()

        if unique_details:
            detail_rows = []
            for detail in unique_details:
                row = {"extra": {}, **detail, "result_id": result_id}
                detail_rows.append(row)
            detail_stmt = insert(OpinionResultDetailDB).values(detail_rows)
            detail_stmt = detail_stmt.on_conflict_do_update(
                index_elements=["result_id", "url"],
                set_=self._detail_update_fields(detail_stmt),
            )
            await self.session.execute(detail_stmt)

        return result_id
