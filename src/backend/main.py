import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app import router
from backend.app.scheduled_task.scheduled_task_scheduler import task_scheduler
from backend.core.log_conf import setup_logging, stop_logging
from backend.database.migrate import run_migrations

setup_logging()

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await run_migrations()
    task_scheduler.start()
    yield
    task_scheduler.shutdown()
    stop_logging()


# 必须使用小写的 app，除非你在启动命令中做了相应修改
app = FastAPI(lifespan=lifespan)

# 注册所有路由

app.include_router(router)

logger.info("项目启动成功")
