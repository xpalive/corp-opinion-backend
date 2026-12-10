import traceback
from typing import Annotated

# Query表名参数的来源是url带的query string
from fastapi import APIRouter, Body, Depends, File, Form, UploadFile

from backend.app.company import (
    DependsCompanyRepository,
    DependsCompanyService,
)
from backend.app.company.company_model import Company
from backend.app.company.company_schema import CompanyQueryParam
from backend.app.company.company_service import CompanyService
from backend.common.pagination import DependsPagination, PageData
from backend.common.response_schema import ResponseSchemaModel, response_base

router = APIRouter(prefix="/company", tags=["企业"])


@router.post("/paginated", summary="分页获取所有企业")
# annotated 把「目标类型」和「怎么拿到这个对象的依赖规则」打包在一起；依赖是延迟执行，不是定义时立刻执行。
# Annotated 用于封装类型及外挂信息
async def paginated(
    page_info: DependsPagination,
    query: Annotated[CompanyQueryParam, Body()],
    rep: DependsCompanyRepository,
) -> ResponseSchemaModel[PageData[Company]]:
    await rep.page(query=query, page=page_info)
    # page_data = await user_service.query_company_paginated(
    # db=db,
    # dept=query.dept,
    # username=query.username,
    # phone=query.phone,
    # status=query.status,
    # )
    page = PageData(total=1, page=1, size=1, total_pages=1, items=[])
    return response_base.success(data=page)


@router.post("/upload")
async def upload(
    serv: DependsCompanyService,
    file: Annotated[UploadFile, File(...)],
    data_owner: Annotated[str, Form(description="备注")],
):
    try:
        data = serv.parse_company_excel(file)
        if not data:
            return response_base.fail(msg="没有读到有效数据")
        await serv.batch_insert_company(data, data_owner)
        return response_base.success(data={"count": len(data)})
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        return response_base.fail(data=f"导入失败：{str(e)}")
