from pydantic import BaseModel, Field


class DataOwnerAnalyzerParam(BaseModel):
    """数据归属与分析器关联配置参数"""

    data_owner: str = Field(description="数据归属")
    analyzer_key: str = Field(description="分析器标识")
