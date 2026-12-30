from pydantic import BaseModel, Field


class DataOwnerPostAnalyzerParam(BaseModel):
    """数据归属与后置 AI 筛选器关联配置参数"""

    data_owner: str = Field(description="数据归属")
    analyzer_key: str = Field(description="筛选器标识")
