from backend.app.ai_provider.provider_registry import (
    ProviderDefinition,
    register_provider,
)
from backend.app.ai_provider.search.deepseek_repository import DeepSeekPersistRepository
from backend.app.ai_provider.search.deepseek_search import DeepSeekSearcher

register_provider(
    ProviderDefinition(
        key="deepseek",
        name="深度求索",
        config_template_path="deepseek.jsonc",
        result_table="deepseek_result",
        detail_table="deepseek_result_detail",
        searcher_cls=DeepSeekSearcher,
        persist_repo_cls=DeepSeekPersistRepository,
    ),
)
