from backend.app.ai_provider.provider_registry import (
    ProviderDefinition,
    register_provider,
)
from backend.app.ai_provider.search.deepseek_agent_search import DeepSeekAgentSearcher
from backend.app.ai_provider.search.search_mapper import DeepSeekDetailMapper

register_provider(
    ProviderDefinition(
        key="deepseek-v2",
        name="深度求索-V2",
        config_template_path="deepseek-agent.jsonc",
        searcher_cls=DeepSeekAgentSearcher,
        detail_mapper_cls=DeepSeekDetailMapper,
    ),
)
