from backend.app.ai_provider.provider_registry import (
    ProviderDefinition,
    register_provider,
)
from backend.app.ai_provider.search.qianfan_search import QianfanSearcher
from backend.app.ai_provider.search.search_mapper import QianfanDetailMapper

register_provider(
    ProviderDefinition(
        key="qianfan",
        name="百度千帆",
        config_template_path="qianfan.jsonc",
        searcher_cls=QianfanSearcher,
        detail_mapper_cls=QianfanDetailMapper,
    ),
)
