from backend.app.ai_provider.search.base_repository import BasePersistRepository
from backend.app.opinion.opinion_model import QianfanResultDB, QianfanResultDetailDB


class QianfanPersistRepository(BasePersistRepository):
    """百度千帆搜索结果持久化"""

    result_model = QianfanResultDB
    detail_model = QianfanResultDetailDB

    def build_detail(
        self, company_credit_code: str, data_owner: str, ref: dict
    ) -> dict:
        return {
            "company_credit_code": company_credit_code,
            "data_owner": data_owner,
            "content": ref.get("content"),
            "date": ref.get("date"),
            "icon": ref.get("icon"),
            "image": ref.get("image"),
            "title": ref.get("title"),
            "type": ref.get("type"),
            "url": ref.get("url", ""),
            "video": ref.get("video"),
            "web_anchor": ref.get("web_anchor"),
            "website": ref.get("website"),
        }

    def _detail_update_fields(self, stmt) -> dict:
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
        }
