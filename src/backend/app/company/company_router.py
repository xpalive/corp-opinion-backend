import traceback
from typing import Annotated

# Query表名参数的来源是url带的query string
from fastapi import APIRouter, Body, File, Form, Path, UploadFile
from fastapi.responses import StreamingResponse

from backend.app.company import (
    DependsCompanyService,
)
from backend.app.company.company_model import Company
from backend.app.company.company_schema import (
    CompanyBatchDeleteParam,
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

router = APIRouter(prefix="/company", tags=["企业"])


@router.post("/paginated", summary="分页获取所有企业")
# annotated 把「目标类型」和「怎么拿到这个对象的依赖规则」打包在一起；依赖是延迟执行，不是定义时立刻执行。
# Annotated 用于封装类型及外挂信息
async def paginated(
    page_info: DependsPagination,
    query: Annotated[CompanyQueryParam, Body()],
    serv: DependsCompanyService,
) -> ResponseSchemaModel[PageData[Company]]:
    page: PageData[Company] = await serv.paginated(query=query, page_info=page_info)
    return response_base.success(data=page)


@router.post("", summary="新增企业")
async def create(
    serv: DependsCompanyService,
    param: Annotated[CompanyParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.create(param))


@router.put("/{id}", summary="修改企业")
async def update(
    serv: DependsCompanyService,
    param: Annotated[CompanyParam, Body()],
    id: int = Path(..., description="企业主键ID"),
) -> ResponseModel:
    try:
        await serv.update(id, param)
        return response_base.success()
    except ValueError as e:
        return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=str(e)))


@router.post("/batch_delete", summary="批量删除企业")
async def batch_delete(
    serv: DependsCompanyService,
    param: Annotated[CompanyBatchDeleteParam, Body()],
) -> ResponseSchemaModel[int]:
    return response_base.success(data=await serv.batch_delete(param.ids))


@router.delete("/{id}", summary="删除企业")
# annotated 把「目标类型」和「怎么拿到这个对象的依赖规则」打包在一起；依赖是延迟执行，不是定义时立刻执行。
# Annotated 用于封装类型及外挂信息
async def del_company(
    serv: DependsCompanyService,
    id: int = Path(..., description="企业主键ID"),
) -> ResponseSchemaModel[int]:
    count: int = await serv.del_company(id)
    return response_base.success(data=count)


@router.post("/upload")
async def upload(
    serv: DependsCompanyService,
    file: Annotated[UploadFile, File(...)],
    data_owner: Annotated[str, Form(description="数据归属")] = "",
) -> ResponseModel:
    try:
        if not data_owner.strip():
            return response_base.fail(res=CustomResponse(code=CustomResponseCode.HTTP_400, msg="请选择数据归属"))
        data = serv.parse_company_excel(file)
        if not data:
            return response_base.fail(
                res=CustomResponse(code=CustomResponseCode.HTTP_400, msg="没有读到有效数据")
            )
        await serv.batch_insert_company(data, data_owner)
        return response_base.success(data=len(data))
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        return response_base.fail(
            res=CustomResponse(code=CustomResponseCode.HTTP_400, msg=f"导入失败：{str(e)}")
        )


@router.post("/download")
async def download(
    serv: DependsCompanyService,
    data_owner: Annotated[str, Form(description="数据归属")],
    tpl: Annotated[bool, Form(description="是否下载模版")],
):
    try:
        if tpl:
            datas = None
            tpl_fileName = "_tpl"
        else:
            datas = await serv.list_all(CompanyQueryParam(data_owner=data_owner))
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
