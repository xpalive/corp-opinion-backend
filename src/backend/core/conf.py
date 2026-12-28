import os
import shutil

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

from backend.core.path_conf import ENV_EXAMPLE_FILE_PATH, ENV_FILE_PATH


class Settings(BaseSettings):
    """全局配置"""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        extra="allow",
        case_sensitive=True,
    )

    # Env
    ENVIRONMENT: str
    # Log
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str | None = None
    # Database
    DATABASE_TYPE: str
    DATABASE_DRIVERNAME: str = 'postgresql+asyncpg'
    DATABASE_URL: str | None = None
    DATABASE_HOST: str
    DATABASE_PORT: int
    DATABASE_USER: str
    DATABASE_PASSWORD: str
    DATABASE_SCHEMA: str
    
    DATABASE_SOURCES: dict = {}
    
    TOKEN_SECRET_KEY: str

    # AI搜索供应商默认配置模版根路径
    AI_PROVIDER_CONFIG_ROOT: str

    # DeepSeek 智能体
    DS_AGENT_API_KEY: str = ""
    DS_AGENT_BASE_URL: str = "https://api.deepseek.com"
    DS_AGENT_MODEL: str = "deepseek-flash"

    # 平安征信
    PAZX_API_ENABLED: bool = False
    PAZX_API_AUTHORIZATION: str = ""
    PAZX_API_APPID: str = ""
    PAZX_API_ADDRESS: str = ""
    PAZX_API_IC_BASE_URL: str = "/pazx/core/ic/icBase"
    PAZX_API_PUBLIC_KEY: str = ""
    PAZX_API_PRIVATE_KEY: str = ""

    DATABASE_ECHO: bool = True
    DATABASE_POOL_ECHO: bool = True


def get_settings() -> Settings:
    """获取全局配置单例"""
    if not ENV_FILE_PATH.exists():
        # 通过 ENV_FILE 显式指定了配置文件却不存在时直接报错，避免静默回退到示例配置
        if os.getenv("ENV_FILE"):
            raise FileNotFoundError(f"指定的环境变量文件不存在：{ENV_FILE_PATH}")
        shutil.copy(ENV_EXAMPLE_FILE_PATH, ENV_FILE_PATH)
    return Settings.settings_cached()


# 创建全局配置实例
settings = get_settings()
