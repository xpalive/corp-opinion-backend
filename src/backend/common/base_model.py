from pydantic import BaseModel, Field
from sqlalchemy.orm import DeclarativeBase


class BaseDB(DeclarativeBase):
    pass

class BasePage(BaseModel):
    page: int = Field(default=1,description="页码")
    size: int = Field(default=10,description="分页数")