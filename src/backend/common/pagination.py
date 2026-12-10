# `Field` 是 Pydantic 里用来给字段加附加规则、说明、默认值、校验的工具。
from collections.abc import Sequence
from typing import Annotated

from fastapi import Depends, Query
from pydantic import BaseModel, Field


class _PageDetails(BaseModel):
    """分页详情"""

    items: list = Field([], description="当前页数据列表")
    total: int = Field(description="数据总条数")
    page: int = Field(description="当前页码")
    size: int = Field(description="每页数量")
    total_pages: int = Field(description="总页数")


class PageData[SchemaT](_PageDetails):
    """
    包含返回数据 schema 的统一返回模型，仅适用于分页接口

    E.g. ::

        @router.get('/test', response_model=ResponseSchemaModel[PageData[GetApiDetail]])
        def test():
            return ResponseSchemaModel[PageData[GetApiDetail]](data=GetApiDetail(...))


        @router.get('/test')
        def test() -> ResponseSchemaModel[PageData[GetApiDetail]]:
            return ResponseSchemaModel[PageData[GetApiDetail]](data=GetApiDetail(...))


        @router.get('/test')
        def test() -> ResponseSchemaModel[PageData[GetApiDetail]]:
            res = CustomResponseCode.HTTP_200
            return ResponseSchemaModel[PageData[GetApiDetail]](code=res.code, msg=res.msg, data=GetApiDetail(...))
    """

    items: Sequence[SchemaT]


class PaginationParam(BaseModel):
    page: int
    size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size

    @property
    def limit(self) -> int:
        return self.size

def pagination_dep(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(10, ge=1, le=100, description="页大小"),
) -> PaginationParam:
    return PaginationParam(page=page, size=size)

# 分页依赖注入
DependsPagination = Annotated[PaginationParam, Depends(pagination_dep)]

# DependsCursorPagination = Depends(pagination_ctx(_CustomCursorPage))
