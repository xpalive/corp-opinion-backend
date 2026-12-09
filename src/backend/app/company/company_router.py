from typing import Annotated

# Query表名参数的来源是url带的query string
from fastapi import APIRouter, Body

from backend.app.company.company_model import Company
from backend.app.company.company_schema import CompanyQueryParam
from backend.common.pagination import PageData
from backend.common.response_schema import ResponseSchemaModel, response_base
from backend.database.db import CurrentSession

router = APIRouter()


@router.post(
    "query_company_paginated",
    summary="分页获取所有企业",
    dependencies=[
        # DependsPagination,
    ],
)
async def query_company_paginated(
    db: CurrentSession,
    query: Annotated[CompanyQueryParam, Body()],
) -> ResponseSchemaModel[PageData[Company]]:
    # page_data = await user_service.query_company_paginated(
        # db=db,
        # dept=query.dept,
        # username=query.username,
        # phone=query.phone,
        # status=query.status,
    # )
    return response_base.success(data=None)
