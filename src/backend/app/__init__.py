from fastapi import APIRouter

from backend.app.agent.ds_agent.analyzers.registry import get_analyzer_registry
from backend.app.agent.ds_agent.post_analyzers.registry import (
    get_analyzer_registry as get_post_analyzer_registry,
)
from backend.app.ai_provider.ai_provider_router import router as ai_provider_router
from backend.app.ai_provider.provider_registry import get_provider_registry
from backend.app.analyzer.analyzer_router import router as analyzer_router
from backend.app.company.company_router import router as company_router
from backend.app.cron_expression.cron_expression_router import (
    router as cron_expression_router,
)
from backend.app.data_owner.data_owner_router import router as data_owner_router
from backend.app.opinion.opinion_cache_router import (
    router as opinion_cache_router,
)
from backend.app.opinion.opinion_router import router as opinion_router
from backend.app.post_analyzer.post_analyzer_router import (
    router as post_analyzer_router,
)
from backend.app.prompt.prompt_router import router as prompt_router
from backend.app.scheduled_task.scheduled_task_router import (
    router as scheduled_task_router,
)
from backend.app.scheduled_task.tasks.registry import get_task_registry
from backend.app.tag.tag_router import router as tag_router

router = APIRouter(prefix='')

router.include_router(ai_provider_router)
router.include_router(analyzer_router)
router.include_router(company_router)
router.include_router(cron_expression_router)
router.include_router(data_owner_router)
router.include_router(opinion_cache_router)
router.include_router(opinion_router)
router.include_router(post_analyzer_router)
router.include_router(prompt_router)
router.include_router(scheduled_task_router)
router.include_router(tag_router)

# 启动时加载供应商/任务/分析器注册模块并校验重复注册
get_provider_registry()
get_task_registry()
get_analyzer_registry()
get_post_analyzer_registry()