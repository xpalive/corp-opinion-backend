from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.opinion.opinion_model import QianfanResultDB, QianfanResultDetailDB


class QianfanPersistRepository:
    """百度千帆搜索结果持久化"""

    def __init__(self, dbtrans: AsyncSession):
        self.dbtrans = dbtrans

    async def save(self, result: dict, details: list[dict]) -> int:
        stmt = insert(QianfanResultDB).values(**result)
        stmt = stmt.on_conflict_do_update(
            index_elements=["company_credit_code", "data_owner"],
            set_={
                "company_id": stmt.excluded.company_id,
                "company_name": stmt.excluded.company_name,
                "content": stmt.excluded.content,
                "finish_reason": stmt.excluded.finish_reason,
                "usage": stmt.excluded.usage,
                "ai_provider": stmt.excluded.ai_provider,
                "search_time": stmt.excluded.search_time,
                "next_update_time": stmt.excluded.next_update_time,
            },
        )
        await self.dbtrans.execute(stmt)

        if details:
            detail_stmt = insert(QianfanResultDetailDB).values(details)
            detail_stmt = detail_stmt.on_conflict_do_update(
                index_elements=["company_credit_code", "data_owner", "url"],
                set_={
                    "content": detail_stmt.excluded.content,
                    "date": detail_stmt.excluded.date,
                    "icon": detail_stmt.excluded.icon,
                    "image": detail_stmt.excluded.image,
                    "title": detail_stmt.excluded.title,
                    "type": detail_stmt.excluded.type,
                    "video": detail_stmt.excluded.video,
                    "web_anchor": detail_stmt.excluded.web_anchor,
                    "website": detail_stmt.excluded.website,
                },
            )
            await self.dbtrans.execute(detail_stmt)

        id_stmt = select(QianfanResultDB.id).where(
            QianfanResultDB.company_credit_code == result["company_credit_code"],
            QianfanResultDB.data_owner == result["data_owner"],
        )
        result_id = (await self.dbtrans.execute(id_stmt)).scalar_one()
        await self.dbtrans.commit()
        return result_id
