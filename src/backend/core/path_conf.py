# src/backend/core/path_conf.py
import os
from pathlib import Path

# 项目根目录
BASE_PATH = Path(__file__).resolve().parent.parent

# 环境变量文件：默认 .env，可通过 ENV_FILE 环境变量指定（如 ENV_FILE=.env.prod）
ENV_FILE_PATH = Path(os.getenv("ENV_FILE", ".env"))
if not ENV_FILE_PATH.is_absolute():
    ENV_FILE_PATH = BASE_PATH / ENV_FILE_PATH

# 环境变量文件示例
ENV_EXAMPLE_FILE_PATH = BASE_PATH / ".env.example"

# 日志文件目录：默认 src/backend/log，可通过环境变量 LOG_DIR 覆盖
LOG_DIR = Path(os.getenv("LOG_DIR") or BASE_PATH / "logs")

# 数据资源目录
DATA_DIR = BASE_PATH / "static"

# 上传文件目录
UPLOAD_DIR = DATA_DIR / "upload"

# 插件目录
PLUGIN_DIR = BASE_PATH / "plugin"
