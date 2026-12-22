from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class OpinionDetailTagRepository:
    """企业舆情详情标签关联表（opinion_result_detail_tag）数据访问（无状态，会话与事务由 Service 层管理）"""

    async def list_by_detail(
        self, session: AsyncSession, detail_id: int
    ) -> list[dict]:
        stmt = text("""
            SELECT id, detail_id, data_category, tag_id, tag_name, sub_tag_id, sub_tag_name
            FROM opinion_result_detail_tag
            WHERE detail_id = :detail_id
            ORDER BY id
        """)
        rows = (
            await session.execute(stmt, {"detail_id": detail_id})
        ).mappings().all()
        return [dict(row) for row in rows]

    async def get_by_id(self, session: AsyncSession, id: int) -> dict | None:
        stmt = text("""
            SELECT id, detail_id, data_category, tag_id, tag_name, sub_tag_id, sub_tag_name
            FROM opinion_result_detail_tag
            WHERE id = :id
        """)
        row = (await session.execute(stmt, {"id": id})).mappings().first()
        return dict(row) if row else None

    async def add(
        self,
        session: AsyncSession,
        detail_id: int,
        *,
        data_category: str,
        tag_id: int,
        tag_name: str,
        sub_tag_id: int,
        sub_tag_name: str,
    ) -> dict | None:
        stmt = text("""
            INSERT INTO opinion_result_detail_tag
              (detail_id, data_category, tag_id, tag_name, sub_tag_id, sub_tag_name)
            VALUES
              (:detail_id, :data_category, :tag_id, :tag_name, :sub_tag_id, :sub_tag_name)
            ON CONFLICT (detail_id, sub_tag_id) DO NOTHING
            RETURNING id, detail_id, data_category, tag_id, tag_name, sub_tag_id, sub_tag_name
        """)
        row = (
            await session.execute(
                stmt,
                {
                    "detail_id": detail_id,
                    "data_category": data_category,
                    "tag_id": tag_id,
                    "tag_name": tag_name,
                    "sub_tag_id": sub_tag_id,
                    "sub_tag_name": sub_tag_name,
                },
            )
        ).mappings().first()
        return dict(row) if row else None

    async def delete(self, session: AsyncSession, id: int) -> None:
        await session.execute(
            text("DELETE FROM opinion_result_detail_tag WHERE id = :id"), {"id": id}
        )
