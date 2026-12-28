import traceback
from typing import Annotated

# Query表名参数的来源是url带的query string
from fastapi import APIRouter, Body, Depends, File, Form, Path, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.company import DependsCompanyService
from backend.app.company.company_model import Company, CompanyNameUpdateResult
from backend.app.company.company_schema import (
    CompanyBatchDeleteParam,
    CompanyNameUpdateParam,
    CompanyParam,
    CompanyQueryParam,
)
from backend.common.pagination import DependsPagination, PageData
from backend.common.response_code import CustomResponse, CustomResponseCode
from backend.common.response_schema import (
    ResponseModel,
    ResponseSchemaModel,
    response_base,
)
from backend.database.db import get_db, get_db_transaction

router = APIRouter(prefix="/company", tags=["企业"])


@router.post("/paginated", summary="分页获取所有企业")
async def paginated(
    db: Annotated[AsyncSession, Depends(get_db)],
    page_info: DependsPagination,
    query: Annotated[CompanyQueryParam, Body()],
    serv: DependsCompanyService,
) -> ResponseSchemaModel[PageData[Company]]:
    page: PageData[Company] = await serv.paginated(db, query=query, page_info=page_info)
    return response_base.success(data=page)


@router.post("", summary="新增企业")
async def create(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCompanyService,
    param: Annotated[CompanyParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.create(db, param))


@router.put("/{id}", summary="修改企业")
async def update(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCompanyService,
    param: Annotated[CompanyParam, Body()],
    id: int = Path(..., description="企业主键ID"),
) -> ResponseModel:
    try:
        await serv.update(db, id, param)
        return response_base.success()
    except ValueError as e:
        await db.rollback()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.post("/{id}/update_name", summary="远程更新企业名称")
async def remote_update_name(
    serv: DependsCompanyService,
    id: int = Path(..., description="企业主键ID"),
) -> ResponseModel:
    try:
        return response_base.success(data=await serv.remote_update_name(id))
    except ValueError as e:
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e))
        )


@router.post("/update_name_by_credit_code", summary="根据统一社会信用代码更新企业名称")
async def update_name_by_credit_code(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCompanyService,
    param: Annotated[CompanyNameUpdateParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(
        data=await serv.update_name_by_credit_code(
            db, param.company_credit_code, param.company_name
        )
    )


@router.post("/batch_delete", summary="批量删除企业")
async def batch_delete(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCompanyService,
    param: Annotated[CompanyBatchDeleteParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.batch_delete(db, param.ids))


@router.delete("/{id}", summary="删除企业")
async def del_company(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCompanyService,
    id: int = Path(..., description="企业主键ID"),
) -> ResponseSchemaModel[int]:
    count: int = await serv.del_company(db, id)
    return response_base.success(data=count)


@router.post("/upload")
async def upload(
    db: Annotated[AsyncSession, Depends(get_db_transaction)],
    serv: DependsCompanyService,
    file: Annotated[UploadFile, File(...)],
    data_owner: Annotated[str, Form(description="数据归属")] = "",
) -> ResponseModel:
    try:
        if not data_owner.strip():
            return response_base.fail(
                res=CustomResponse(
                    code=CustomResponseCode.HTTP_400, msg="请选择数据归属"
                )
            )
        data = serv.parse_company_excel(file)
        if not data:
            return response_base.fail(
                res=CustomResponse(
                    code=CustomResponseCode.HTTP_400, msg="没有读到有效数据"
                )
            )
        await serv.batch_insert_company(db, data, data_owner)
        return response_base.success(data=len(data))
    except Exception as e:  # noqa: BLE001
        await db.rollback()
        traceback.print_exc()
        return response_base.fail(
            res=CustomResponse(
                code=CustomResponseCode.HTTP_400, msg=f"导入失败：{str(e)}"
            )
        )


@router.post("/download")
async def download(
    db: Annotated[AsyncSession, Depends(get_db)],
    serv: DependsCompanyService,
    data_owner: Annotated[str, Form(description="数据归属")],
    tpl: Annotated[bool, Form(description="是否下载模版")],
):
    try:
        if tpl:
            datas = None
            tpl_fileName = "_tpl"
        else:
            datas = await serv.list_all(db, CompanyQueryParam(data_owner=data_owner))
            tpl_fileName = ""
        output = serv.generate_company_excel(datas=datas)
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{data_owner}_company_export{tpl_fileName}.xlsx"'
            },
        )
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        return response_base.fail(data=f"导出失败：{str(e)}")
