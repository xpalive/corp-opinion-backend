from abc import abstractmethod


class DetailMapper:
    @abstractmethod
    def build_detail(self, ref: dict) -> dict:
        """搜索结果详情字段映射"""
        

class DeepSeekDetailMapper(DetailMapper):
    """深度求索搜索结果详情字段映射"""

    def build_detail(self, ref: dict) -> dict:
        return {
            "type": ref.get("type"),
            "url": ref.get("url", ""),
            "title": ref.get("title"),
            "content": ref.get("content"),
        }


class QianfanDetailMapper(DetailMapper):
    """百度千帆搜索结果详情字段映射"""

    def build_detail(self, ref: dict) -> dict:
        return {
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
