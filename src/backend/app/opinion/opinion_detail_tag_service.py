from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.opinion.opinion_detail_tag_repository import (
    OpinionDetailTagRepository,
)
from backend.app.opinion.opinion_model import OpinionDetailTag, ProcessStatus
from backend.app.opinion.opinion_repository import CompanyOpinionRepository
from backend.app.opinion.opinion_schema import OpinionDetailTagParam
from backend.app.tag.tag_model import SubTagDB, TagDB
from backend.app.tag.tag_repository import TagRepository


class OpinionDetailTagService:
    """企业舆情详情标签服务，负责详情标签与详情表字段的原子更新"""

    async def list_detail_tags(
        self, db: AsyncSession, detail_id: int
    ) -> list[OpinionDetailTag]:
        rows = await OpinionDetailTagRepository(db).list_by_detail(detail_id)
        return [OpinionDetailTag(**row) for row in rows]

    async def add_detail_tag(
        self,
        db: AsyncSession,
        detail_id: int,
        param: OpinionDetailTagParam,
        process_status: int = ProcessStatus.MANUAL_CONFIRMED,
    ) -> OpinionDetailTag:
        tag_rep = TagRepository(db)
        tag = await tag_rep.get_by_id(TagDB, param.tag_id)
        if not tag:
            raise ValueError("一级标签不存在")
        sub_tag = await tag_rep.get_by_id(SubTagDB, param.sub_tag_id)
        if not sub_tag:
            raise ValueError("二级标签不存在")
        if sub_tag.tag_id != tag.id:
            raise ValueError("二级标签不属于所选一级标签")
        detail_rep = CompanyOpinionRepository(db)
        detail = await detail_rep.get_detail(detail_id)
        if not detail:
            raise ValueError("详情不存在")
        row = await OpinionDetailTagRepository(db).add(
            detail_id,
            data_category=param.data_category,
            tag_id=tag.id,
            tag_name=tag.name,
            sub_tag_id=sub_tag.id,
            sub_tag_name=sub_tag.name,
        )
        if not row:
            raise ValueError("该标签已打，请勿重复打标签")
        updated = await detail_rep.update_detail_tag_count(
            detail_id,
            detail["version"],
            1,
            process_status=process_status,
        )
        if not updated:
            raise ValueError("数据已被修改，请重试")
        return OpinionDetailTag(**row)

    async def remove_detail_tag(self, db: AsyncSession, id: int) -> None:
        tag_rep = OpinionDetailTagRepository(db)
        tag_row = await tag_rep.get_by_id(id)
        if not tag_row:
            raise ValueError("标签不存在")
        detail_rep = CompanyOpinionRepository(db)
        detail = await detail_rep.get_detail(tag_row["detail_id"])
        if not detail:
            raise ValueError("详情不存在")
        await tag_rep.delete(id)
        updated = await detail_rep.update_detail_tag_count(
            detail["id"],
            detail["version"],
            -1,
            process_status=ProcessStatus.MANUAL_CONFIRMED,
        )
        if not updated:
            raise ValueError("数据已被修改，请重试")
