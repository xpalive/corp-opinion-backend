# src/backend/core/path_conf.py
from pathlib import Path

# 项目根目录
BASE_PATH = Path(__file__).resolve().parent.parent

# 环境变量文件
ENV_FILE_PATH = BASE_PATH / ".env"

# 环境变量文件示例
ENV_EXAMPLE_FILE_PATH = BASE_PATH / ".env.example"

# 日志文件路径
LOG_DIR = BASE_PATH / "log"

# 数据资源目录
DATA_DIR = BASE_PATH / "static"

# 上传文件目录
UPLOAD_DIR = DATA_DIR / "upload"

# 插件目录
PLUGIN_DIR = BASE_PATH / "plugin"
