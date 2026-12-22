from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.opinion.opinion_model import (
    OpinionResultDB,
    OpinionResultDetailDB,
)


class BasePersistRepository(ABC):
    """搜索结果持久化基类：所有供应商共用 opinion_result / opinion_result_detail 表，
    子类只负责将各自搜索结果引用映射为详情字段"""

    def __init__(self, dbtrans: AsyncSession):
        self.dbtrans = dbtrans

    @abstractmethod
    def build_detail(self, ref: dict) -> dict:
        """将搜索结果中的引用转换为详情表字段"""

    def _detail_update_fields(self, stmt) -> dict:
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

    async def save(self, result: dict, details: list[dict]) -> int:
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
        await self.dbtrans.execute(result_stmt)

        # 同批次按 url 去重，避免同一次搜索的重复引用触发唯一约束冲突
        unique_details = []
        seen_urls: set[str] = set()
        for detail in details:
            url = detail.get("url")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            unique_details.append(detail)

        id_stmt = select(OpinionResultDB.id).where(
            OpinionResultDB.company_credit_code == result["company_credit_code"],
            OpinionResultDB.data_owner == result["data_owner"],
            OpinionResultDB.ai_provider == result["ai_provider"],
        )
        result_id = (await self.dbtrans.execute(id_stmt)).scalar_one()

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
            await self.dbtrans.execute(detail_stmt)

        await self.dbtrans.commit()
        return result_id
