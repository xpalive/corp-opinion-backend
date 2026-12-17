from backend.app.ai_provider.search.base_repository import BasePersistRepository
from backend.app.opinion.opinion_model import DeepSeekResultDB, DeepSeekResultDetailDB


class DeepSeekPersistRepository(BasePersistRepository):
    """深度求索搜索结果持久化"""

    result_model = DeepSeekResultDB
    detail_model = DeepSeekResultDetailDB

    def build_detail(
        self, company_credit_code: str, data_owner: str, ref: dict
    ) -> dict:
        return {
            "company_credit_code": company_credit_code,
            "data_owner": data_owner,
            "type": ref.get("type"),
            "url": ref.get("url", ""),
            "title": ref.get("title"),
            "content": ref.get("content"),
        }

    def _detail_update_fields(self, stmt) -> dict:
        return {
            "type": stmt.excluded.type,
            "url": stmt.excluded.url,
            "title": stmt.excluded.title,
            "content": stmt.excluded.content,
        }
