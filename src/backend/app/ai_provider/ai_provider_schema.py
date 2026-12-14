from pydantic import BaseModel, Field


class AiProviderCreateParam(BaseModel):
    """新增供应商参数"""

    name: str = Field(description="供应商名称")
    icon: str = Field(default="", description="图标")


class AiProviderUpdateParam(BaseModel):
    """修改供应商参数"""

    name: str = Field(description="供应商名称")
    icon: str = Field(default="", description="图标")


class AiProviderTemplateParam(BaseModel):
    """保存模版说明参数"""

    config_template: str = Field(description="配置项模版说明")


class AiProviderConfigParam(BaseModel):
    """保存配置项参数"""

    config: str = Field(description="配置项")


class AiProviderEnabledParam(BaseModel):
    """启用/禁用参数"""

    enabled: bool = Field(description="是否启用")
