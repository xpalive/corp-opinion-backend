import shutil

from pydantic import Field, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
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
    # Database
    DATABASE_TYPE: str
    DATABASE_DRIVERNAME: str
    DATABASE_URL: str
    DATABASE_HOST: str
    DATABASE_PORT: int
    DATABASE_USER: str
    DATABASE_PASSWORD: str
    DATABASE_SCHEMA: str | None = None
    
    DATABASE_SOURCES: dict = {}
    
    TOKEN_SECRET_KEY: str
    
    DATABASE_ECHO: bool = True
    DATABASE_POOL_ECHO: bool = True


def get_settings() -> Settings:
    """获取全局配置单例"""
    if not ENV_FILE_PATH.exists():
        shutil.copy(ENV_EXAMPLE_FILE_PATH, ENV_FILE_PATH)
    return Settings.settings_cached()


# 创建全局配置实例
settings = get_settings()
