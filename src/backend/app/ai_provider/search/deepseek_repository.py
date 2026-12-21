from backend.app.ai_provider.search.base_repository import BasePersistRepository


class DeepSeekPersistRepository(BasePersistRepository):
    """深度求索搜索结果详情字段映射"""

    def build_detail(self, ref: dict) -> dict:
        return {
            "type": ref.get("type"),
            "url": ref.get("url", ""),
            "title": ref.get("title"),
            "content": ref.get("content"),
        }
