from pydantic import BaseModel, Field
from sqlalchemy.orm import Mapped, mapped_column

from backend.common.base_model import BaseDB


class CronExpression(BaseModel):
    """Cron表达式"""

    id: int = Field(description="Cron表达式主键")
    expression: str = Field(description="Cron表达式")
    description: str = Field(description="表达式说明")
    sort: int = Field(description="排序")


class CronExpressionDB(BaseDB):
    __tablename__ = "cron_expression"
    id: Mapped[int] = mapped_column(primary_key=True)
    expression: Mapped[str]
    description: Mapped[str]
    sort: Mapped[int] = mapped_column(default=0)
