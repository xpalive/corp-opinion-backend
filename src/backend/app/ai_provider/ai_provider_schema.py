from pydantic import BaseModel, Field


class AiProviderConfigParam(BaseModel):
    """保存配置项参数"""

    config: str = Field(description="配置项")


class AiProviderEnabledParam(BaseModel):
    """启用/禁用参数"""

    enabled: bool = Field(description="是否启用")


class AiProviderIconParam(BaseModel):
    """图标参数"""

    icon: str = Field(description="图标")


class AiProviderSortParam(BaseModel):
    """排序参数"""

    sort: int = Field(description="排序")
