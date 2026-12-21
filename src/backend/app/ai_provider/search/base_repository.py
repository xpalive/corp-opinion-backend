from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession


class BasePersistRepository(ABC):
    """搜索结果持久化基类：统一结果表/详情表的写入流程，子类提供各自模型与字段映射"""

    result_model: type
    detail_model: type

    def __init__(self, dbtrans: AsyncSession):
        self.dbtrans = dbtrans

    @abstractmethod
    def build_detail(
        self, company_credit_code: str, data_owner: str, ref: dict
    ) -> dict:
        """将搜索结果中的引用转换为当前供应商详情表字段"""

    @abstractmethod
    def _detail_update_fields(self, stmt) -> dict:
        """详情表发生冲突时需要更新的字段"""

    async def save(self, result: dict, details: list[dict]) -> int:
        result_stmt = insert(self.result_model).values(**result)
        result_stmt = result_stmt.on_conflict_do_update(
            index_elements=["company_credit_code", "data_owner"],
            set_={
                "company_id": result_stmt.excluded.company_id,
                "company_name": result_stmt.excluded.company_name,
                "content": result_stmt.excluded.content,
                "finish_reason": result_stmt.excluded.finish_reason,
                "usage": result_stmt.excluded.usage,
                "ai_provider": result_stmt.excluded.ai_provider,
                "search_time": result_stmt.excluded.search_time,
                "next_update_time": result_stmt.excluded.next_update_time,
                "keyword": result_stmt.excluded.keyword,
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

        if unique_details:
            detail_stmt = insert(self.detail_model).values(unique_details)
            detail_stmt = detail_stmt.on_conflict_do_update(
                index_elements=["company_credit_code", "data_owner", "url"],
                set_=self._detail_update_fields(detail_stmt),
            )
            await self.dbtrans.execute(detail_stmt)

        id_stmt = select(self.result_model.id).where(
            self.result_model.company_credit_code == result["company_credit_code"],
            self.result_model.data_owner == result["data_owner"],
        )
        result_id = (await self.dbtrans.execute(id_stmt)).scalar_one()
        await self.dbtrans.commit()
        return result_id
