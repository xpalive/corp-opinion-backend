from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Body, Depends, Path, Response
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agent.ds_agent.opinion_analyzer import analyze_opinion_detail
from backend.app.opinion import (
    DependsCompanyOpinionService,
    DependsOpinionDetailTagService,
)
from backend.app.opinion.opinion_model import (
    OpinionCard,
    OpinionDetailItem,
    OpinionDetailStats,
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
    db: Annotated[AsyncSession, Depends(get_db)],
    page_info: DependsPagination,
    query: Annotated[OpinionQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseSchemaModel[PageData[OpinionCard]]:
    page: PageData[OpinionCard] = await serv.paginated(db, query, page_info)
    return response_base.success(data=page)


@router.post("/detail/paginated", summary="分页获取企业舆情详情")
async def detail_paginated(
    db: Annotated[AsyncSession, Depends(get_db)],
    page_info: DependsPagination,
    query: Annotated[OpinionDetailQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseSchemaModel[PageData[OpinionDetailItem]]:
    page: PageData[OpinionDetailItem] = await serv.detail_paginated(
        db, query, page_info
    )
    return response_base.success(data=page)


@router.post("/detail/stats", summary="获取企业舆情详情统计信息")
async def detail_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    query: Annotated[OpinionDetailQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseSchemaModel[OpinionDetailStats]:
    stats: OpinionDetailStats = await serv.detail_stats(db, query)
    return response_base.success(data=stats)


@router.post("/detail/export", summary="导出企业舆情详情")
async def export_detail(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    query: Annotated[OpinionDetailQueryParam, Body()],
    serv: DependsCompanyOpinionService,
) -> Response:
    content, filename = await serv.export_details(db, query)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"
        },
    )


@router.post("/detail/status", summary="修改企业舆情详情处理状态")
async def update_detail_status(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    param: Annotated[OpinionDetailStatusParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseModel:
    await serv.update_detail_status(db, param.ids, param.process_status)
    return response_base.success()


@router.post("/detail/{detail_id}/ai_analyze", summary="AI分析企业舆情详情并自动打标签")
async def ai_analyze_detail(
    detail_id: int = Path(..., description="详情主键ID"),
    param: OpinionAnalyzeParam | None = Body(default=None),
) -> ResponseModel:
    try:
        result = await analyze_opinion_detail(
            detail_id, model=param.model if param else None
        )
        return response_base.success(data=result)
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.post("/detail", summary="获取企业舆情结果详情")
async def detail(
    db: Annotated[AsyncSession, Depends(get_db)],
    param: Annotated[OpinionDetailParam, Body()],
    serv: DependsCompanyOpinionService,
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.detail(db, param))
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.get("/detail/{detail_id}/tags", summary="获取企业舆情详情标签列表")
async def detail_tags(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsOpinionDetailTagService,
    detail_id: int = Path(..., description="详情主键ID"),
) -> ResponseSchemaModel[list[OpinionDetailTag]]:
    return response_base.success(data=await serv.list_detail_tags(db, detail_id))


@router.post("/detail/{detail_id}/tag", summary="为企业舆情详情打标签")
async def add_detail_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsOpinionDetailTagService,
    param: Annotated[OpinionDetailTagParam, Body()],
    detail_id: int = Path(..., description="详情主键ID"),
) -> ResponseModel:
    try:
        return response_base.success(
            data=await serv.add_detail_tag(db, detail_id, param)
        )
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.delete("/detail/tag/{id}", summary="删除企业舆情详情标签")
async def remove_detail_tag(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsOpinionDetailTagService,
    id: int = Path(..., description="详情标签关联主键ID"),
) -> ResponseModel:
    try:
        await serv.remove_detail_tag(db, id)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.delete("/result/{id}", summary="删除企业舆情结果")
async def delete_result(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCompanyOpinionService,
    id: int = Path(..., description="结果主键ID"),
) -> ResponseModel:
    await serv.delete_result(db, id)
    return response_base.success()


@router.post("/search", summary="搜索并保存企业舆情")
async def search(
    serv: DependsCompanyOpinionService,
    param: Annotated[OpinionSearchParam, Body()],
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.search(param))
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )
