from backend.app.ai_provider.provider_registry import (
    ProviderDefinition,
    register_provider,
)
from backend.app.ai_provider.search.qianfan_repository import QianfanPersistRepository
from backend.app.ai_provider.search.qianfan_search import QianfanSearcher

register_provider(
    ProviderDefinition(
        key="qianfan",
        name="百度千帆",
        config_template_path="qianfan.jsonc",
        result_table="qianfan_result",
        detail_table="qianfan_result_detail",
        searcher_cls=QianfanSearcher,
        persist_repo_cls=QianfanPersistRepository,
    ),
)
