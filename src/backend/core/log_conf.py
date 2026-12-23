import atexit
import logging
import sys
from logging.handlers import QueueHandler, QueueListener
from pathlib import Path
from queue import Queue

from backend.core.conf import settings
from backend.core.path_conf import LOG_DIR

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d %(funcName)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
# 异步日志队列容量，队列满时丢弃日志而不阻塞业务线程
LOG_QUEUE_MAXSIZE = 10000

_log_listener: QueueListener | None = None


def _resolve_log_dir() -> Path:
    """日志目录：优先使用配置项 LOG_DIR，未配置时使用 path_conf 中的 LOG_DIR"""
    return Path(settings.LOG_DIR) if settings.LOG_DIR else LOG_DIR


def setup_logging() -> None:
    """初始化全局异步日志：业务线程只入队，后台线程写控制台和 backend.log"""
    global _log_listener
    if _log_listener is not None:
        return

    log_dir = _resolve_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)
    handlers: list[logging.Handler] = [
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_dir / "backend.log", encoding="utf-8"),
    ]
    for handler in handlers:
        handler.setFormatter(formatter)

    log_queue: Queue = Queue(maxsize=LOG_QUEUE_MAXSIZE)
    queue_handler = QueueHandler(log_queue)

    root_logger = logging.getLogger()
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    root_logger.setLevel(level)
    root_logger.handlers.clear()
    root_logger.addHandler(queue_handler)

    # 让 uvicorn 日志也走 root 的统一处理器，避免与自带 handler 重复输出
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True

    _log_listener = QueueListener(log_queue, *handlers, respect_handler_level=True)
    _log_listener.start()
    atexit.register(stop_logging)


def stop_logging() -> None:
    """停止后台写日志线程，并等待队列中剩余日志写完"""
    global _log_listener
    if _log_listener is None:
        return
    _log_listener.stop()
    _log_listener = None
