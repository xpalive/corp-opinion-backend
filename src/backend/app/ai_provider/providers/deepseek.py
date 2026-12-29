from backend.app.ai_provider.provider_registry import (
    ProviderDefinition,
    register_provider,
)
from backend.app.ai_provider.search.deepseek_search import DeepSeekSearcher
from backend.app.ai_provider.search.search_mapper import DeepSeekDetailMapper

register_provider(
    ProviderDefinition(
        key="deepseek",
        name="深度求索",
        config_template_path="deepseek.jsonc",
        searcher_cls=DeepSeekSearcher,
        detail_mapper_cls=DeepSeekDetailMapper,
    ),
)
