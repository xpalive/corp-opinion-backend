from sqlalchemy import delete, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.opinion.opinion_cache_model import (
    CacheProcessStatus,
    OpinionResultCacheDB,
    OpinionResultDetailCacheDB,
)
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_schema import OpinionQueryParam
from backend.common.pagination import PaginationParam


class OpinionResultCacheRepository:
    """企业舆情搜索结果缓存表数据访问（不管理事务，事务由 Service 层负责）"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def paginated(
        self,
        query: OpinionQueryParam,
        page_info: PaginationParam,
    ) -> list[dict]:
        where, params = CompanyOpinionRepository._result_filter(query)
        stmt = text(f"""
            SELECT id, company_id, company_name, company_credit_code,
                   data_owner, ai_provider, search_time, next_update_time
            FROM opinion_result_cache
            WHERE {where}
            ORDER BY id ASC
            LIMIT :limit OFFSET :offset
        """)
        params["limit"] = page_info.limit
        params["offset"] = page_info.offset
        rows = (await self.session.execute(stmt, params)).mappings().all()
        return [dict(row) for row in rows]

    async def count(self, query: OpinionQueryParam) -> int:
        where, params = CompanyOpinionRepository._result_filter(query)
        stmt = text(f"""
            SELECT COUNT(*)
            FROM opinion_result_cache
            WHERE {where}
        """)
        return (await self.session.execute(stmt, params)).scalar_one()

    async def get_by_company(
        self,
        company_credit_code: str,
        data_owner: str,
        ai_provider: str,
    ) -> OpinionResultCacheDB | None:
        stmt = select(OpinionResultCacheDB).where(
            OpinionResultCacheDB.company_credit_code == company_credit_code,
            OpinionResultCacheDB.data_owner == data_owner,
            OpinionResultCacheDB.ai_provider == ai_provider,
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_id(self, id: int) -> OpinionResultCacheDB | None:
        stmt = select(OpinionResultCacheDB).where(OpinionResultCacheDB.id == id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def update_process_status(
        self,
        id: int,
        process_status: int,
        analysis_result: str | None = None,
    ) -> None:
        values: dict = {"process_status": process_status}
        if analysis_result is not None:
            values["analysis_result"] = analysis_result
        await self.session.execute(
            update(OpinionResultCacheDB)
            .where(OpinionResultCacheDB.id == id)
            .values(**values)
        )

    async def list_details(
        self, result_id: int
    ) -> list[OpinionResultDetailCacheDB]:
        stmt = (
            select(OpinionResultDetailCacheDB)
            .where(OpinionResultDetailCacheDB.result_id == result_id)
            .order_by(OpinionResultDetailCacheDB.id)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def delete_result(self, id: int) -> None:
        await self.session.execute(
            delete(OpinionResultDetailCacheDB).where(
                OpinionResultDetailCacheDB.result_id == id
            )
        )
        await self.session.execute(
            delete(OpinionResultCacheDB).where(OpinionResultCacheDB.id == id)
        )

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
        """保存搜索结果及详情到缓存表，调用方事务负责提交/回滚"""
        result_stmt = insert(OpinionResultCacheDB).values(
            **result, process_status=CacheProcessStatus.UNPROCESSED
        )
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
                "process_status": CacheProcessStatus.UNPROCESSED,
                "analysis_result": None,
            },
        )
        await self.session.execute(result_stmt)

        id_stmt = select(OpinionResultCacheDB.id).where(
            OpinionResultCacheDB.company_credit_code
            == result["company_credit_code"],
            OpinionResultCacheDB.data_owner == result["data_owner"],
            OpinionResultCacheDB.ai_provider == result["ai_provider"],
        )
        result_id = (await self.session.execute(id_stmt)).scalar_one()

        # 缓存详情仅保留本次搜索结果
        await self.session.execute(
            delete(OpinionResultDetailCacheDB).where(
                OpinionResultDetailCacheDB.result_id == result_id
            )
        )
        unique_details = self._unique_details(details)
        if unique_details:
            detail_rows = [
                {"extra": {}, **detail, "result_id": result_id}
                for detail in unique_details
            ]
            await self.session.execute(
                insert(OpinionResultDetailCacheDB).values(detail_rows)
            )

        return result_id
