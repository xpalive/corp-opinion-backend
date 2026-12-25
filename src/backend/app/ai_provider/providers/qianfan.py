from backend.app.ai_provider.provider_registry import (
    ProviderDefinition,
    register_provider,
)
from backend.app.ai_provider.search.qianfan_mapper import QianfanDetailMapper
from backend.app.ai_provider.search.qianfan_search import QianfanSearcher

register_provider(
    ProviderDefinition(
        key="qianfan",
        name="百度千帆",
        config_template_path="qianfan.jsonc",
        searcher_cls=QianfanSearcher,
        detail_mapper_cls=QianfanDetailMapper,
    ),
)
