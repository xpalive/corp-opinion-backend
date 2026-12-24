"""定时任务模块：新增任务文件后由 registry 自动发现并导入，无需在此手动导入。"""
from backend.app.scheduled_task.tasks import (
    opinion_ai_analysis,  # noqa: F401
    opinion_search,  # noqa: F401
)
