from backend.app.ai_provider.provider_registry import (
    ProviderDefinition,
    register_provider,
)
from backend.app.ai_provider.search.deepseek_mapper import DeepSeekDetailMapper
from backend.app.ai_provider.search.deepseek_search import DeepSeekSearcher

register_provider(
    ProviderDefinition(
        key="deepseek",
        name="深度求索",
        config_template_path="deepseek.jsonc",
        searcher_cls=DeepSeekSearcher,
        detail_mapper_cls=DeepSeekDetailMapper,
    ),
)
