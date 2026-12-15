from typing import Annotated

from fastapi import APIRouter, Body, Path, Query

from backend.app.opinion import DependsCompanyOpinionService
from backend.app.opinion.opinion_model import OpinionCard
from backend.app.opinion.opinion_schema import (
    OpinionDetailParam,
    OpinionQueryParam,
    OpinionSearchParam,
)
from backend.common.pagination import DependsPagination, PageData
from backend.common.response_code import CustomResponse
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)

router = APIRouter(prefix="/company_opinion", tags=["企业舆情"])


@router.post("/paginated", summary="分页获取企业舆情")
async def paginated(
    page_info: DependsPagination,
    query: Annotated[OpinionQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseSchemaModel[PageData[OpinionCard]]:
    page: PageData[OpinionCard] = await serv.paginated(query, page_info)
    return response_base.success(data=page)


@router.post("/detail", summary="获取企业舆情结果详情")
async def detail(
    param: Annotated[OpinionDetailParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.detail(param))
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=400, msg=str(e)))


@router.delete("/result/{id}", summary="删除企业舆情结果")
async def delete_result(
    serv: DependsCompanyOpinionService,
    ai_provider: str = Query(..., description="AI搜索供应商"),
    id: int = Path(..., description="结果主键ID"),
) -> ResponseModel:
    await serv.delete_result(ai_provider, id)
    return response_base.success()


@router.post("/search", summary="搜索并保存企业舆情")
async def search(
    serv: DependsCompanyOpinionService,
    param: Annotated[OpinionSearchParam, Body()],
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.search(param))
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=400, msg=str(e)))
