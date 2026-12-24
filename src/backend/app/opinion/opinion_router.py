from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Body, Depends, Path, Response
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.ds_agent.opinion_analyzer import analyze_opinion_detail
from backend.app.opinion import DependsCompanyOpinionService
from backend.app.opinion.opinion_model import (
    OpinionCard,
    OpinionDetailItem,
    OpinionDetailTag,
)
from backend.app.opinion.opinion_schema import (
    OpinionAnalyzeParam,
    OpinionDetailParam,
    OpinionDetailQueryParam,
    OpinionDetailStatusParam,
    OpinionDetailTagParam,
    OpinionQueryParam,
    OpinionSearchParam,
)
from backend.common.pagination import DependsPagination, PageData
from backend.common.response_code import CustomResponse, CustomResponseCode
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/company_opinion", tags=["企业舆情"])


@router.post("/paginated", summary="分页获取企业舆情")
async def paginated(
    page_info: DependsPagination,
    query: Annotated[OpinionQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseSchemaModel[PageData[OpinionCard]]:
    page: PageData[OpinionCard] = await serv.paginated(query, page_info)
    return response_base.success(data=page)


@router.post("/detail/paginated", summary="分页获取企业舆情详情")
async def detail_paginated(
    page_info: DependsPagination,
    query: Annotated[OpinionDetailQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseSchemaModel[PageData[OpinionDetailItem]]:
    page: PageData[OpinionDetailItem] = await serv.detail_paginated(
        query, page_info
    )
    return response_base.success(data=page)


@router.post("/detail/export", summary="导出企业舆情详情")
async def export_detail(
    query: Annotated[OpinionDetailQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> Response:
    content, filename = await serv.export_details(query)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"
        },
    )


@router.post("/detail/status", summary="修改企业舆情详情处理状态")
async def update_detail_status(
    param: Annotated[OpinionDetailStatusParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseModel:
    await serv.update_detail_status(param.ids, param.process_status)
    return response_base.success()


@router.post("/detail/{detail_id}/ai_analyze", summary="AI分析企业舆情详情并自动打标签")
async def ai_analyze_detail(
    db: Annotated[AsyncSession, Depends(get_db)],
    dbtrans: Annotated[AsyncSession, Depends(get_db_transaction)],
    detail_id: int = Path(..., description="详情主键ID"),
    param: OpinionAnalyzeParam | None = Body(default=None),
) -> ResponseModel:
    try:
        result = await analyze_opinion_detail(
            db, dbtrans, detail_id, model=param.model if param else None
        )
        return response_base.success(data=result)
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.post("/detail", summary="获取企业舆情结果详情")
async def detail(
    param: Annotated[OpinionDetailParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.detail(param))
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.get("/detail/{detail_id}/tags", summary="获取企业舆情详情标签列表")
async def detail_tags(
    serv: DependsCompanyOpinionService,
    detail_id: int = Path(..., description="详情主键ID"),
) -> ResponseSchemaModel[list[OpinionDetailTag]]:
    return response_base.success(data=await serv.list_detail_tags(detail_id))


@router.post("/detail/{detail_id}/tag", summary="为企业舆情详情打标签")
async def add_detail_tag(
    serv: DependsCompanyOpinionService,
    param: Annotated[OpinionDetailTagParam, Body()],
    detail_id: int = Path(..., description="详情主键ID"),
) -> ResponseModel:
    try:
        return response_base.success(
            data=await serv.add_detail_tag(detail_id, param)
        )
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.delete("/detail/tag/{id}", summary="删除企业舆情详情标签")
async def remove_detail_tag(
    serv: DependsCompanyOpinionService,
    id: int = Path(..., description="详情标签关联主键ID"),
) -> ResponseModel:
    try:
        await serv.remove_detail_tag(id)
        return response_base.success()
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.delete("/result/{id}", summary="删除企业舆情结果")
async def delete_result(
    serv: DependsCompanyOpinionService,
    id: int = Path(..., description="结果主键ID"),
) -> ResponseModel:
    await serv.delete_result(id)
    return response_base.success()


@router.post("/search", summary="搜索并保存企业舆情")
async def search(
    serv: DependsCompanyOpinionService,
    param: Annotated[OpinionSearchParam, Body()],
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.search(param))
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))
