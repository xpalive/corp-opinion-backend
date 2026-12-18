from io import BytesIO

import pandas as pd
from fastapi import UploadFile

from backend.app.company.company_model import Company, CompanyDB
from backend.app.company.company_repository import CompanyRepository
from backend.app.company.company_schema import CompanyParam, CompanyQueryParam
from backend.common.pagination import PageData, PaginationParam
from backend.utils.utils import orm_mapper, page_mapper


class CompanyService:
    def __init__(self, rep: CompanyRepository):
        self.rep = rep

    def parse_company_excel(self, file: UploadFile) -> list[dict]:
        if not file.filename.lower().endswith(".xlsx"):
            raise ValueError("仅支持 .xlsx 文件")

        # 读取内存流，避免落地临时文件
        content = file.file.read()
        df = pd.read_excel(
            BytesIO(content), dtype={"统一社会信用代码": str}, keep_default_na=False
        )

        # 列名校验
        expect_cols = ["企业名称", "统一社会信用代码", "优先级"]
        if not all(c in df.columns for c in expect_cols):
            raise ValueError("Excel 表头必须包含：企业名称、统一社会信用代码、优先级")

        df = df.rename(
            columns={
                "企业名称": "company_name",
                "统一社会信用代码": "company_credit_code",
                "优先级": "priority",
            }
        )

        # 简单清洗过滤
        df["company_name"] = df["company_name"].astype(str).str.strip()
        df["company_credit_code"] = df["company_credit_code"].astype(str).str.strip()
        df["priority"] = (
            pd.to_numeric(df["priority"], errors="coerce").fillna(0).astype(int)
        )

        # 过滤空名称、空信用代码
        df = df[df["company_name"] != ""]
        df = df[df["company_credit_code"] != ""]

        return df.to_dict("records")

    async def batch_insert_company(self, data_list: list[dict], data_owner: str):
        await self.rep.onConflictDoUpdateValues(data_list, data_owner)
        
    async def del_company(self, id: int) -> int:
        return await self.rep.del_company(id)

    async def batch_delete(self, ids: list[int]) -> int:
        return await self.rep.del_companies(ids)

    async def create(self, param: CompanyParam) -> int:
        obj = await self.rep.add(**param.model_dump())
        return obj.id

    async def update(self, id: int, param: CompanyParam) -> None:
        await self.rep.update(id, **param.model_dump())

    async def paginated(
        self, query: CompanyQueryParam, page_info: PaginationParam
    ) -> PageData[Company]:
        objs: list[CompanyDB] = await self.rep.paginated(
            query=query, page_info=page_info
        )
        count: int = await self.rep.count(query=query)
        return page_mapper.build_page_data(
            objs=objs, dto_cls=Company, pagination_param=page_info, total=count
        )

    async def list_all(self, query: CompanyQueryParam | None = None) -> list[CompanyDB]:
        records = await self.rep.list_all(query=query)
        return orm_mapper.list_to_dto(objs=records, dto_cls=Company)

    def generate_company_excel(self, datas: list[Company] | None = None) -> BytesIO:
        """records 为空时导出空白模板（仅表头），保证可直接回填后再导入。"""
        EXPORT_COLUMNS = ["企业名称", "统一社会信用代码", "优先级"]
        FIELD_MAPPING = {
            "company_name": "企业名称",
            "company_credit_code": "统一社会信用代码",
            "priority": "优先级",
        }

        if datas:
            df = pd.DataFrame([item.model_dump() for item in datas]).rename(
                columns=FIELD_MAPPING
            )
            # 只保留约定列并强制顺序，多余字段丢弃，避免导入时校验失败
            df = df.reindex(columns=EXPORT_COLUMNS)
            # 信用代码必须是文本，防止 Excel 把纯数字串转成科学计数法
            df["统一社会信用代码"] = df["统一社会信用代码"].astype(str)
            df["优先级"] = (
                pd.to_numeric(df["优先级"], errors="coerce").fillna(0).astype(int)
            )
        else:
            # 空数据 → 模板：只有表头
            df = pd.DataFrame(
                [
                    {
                        "企业名称": "示例企业有限公司",
                        "统一社会信用代码": "91320500MA1EXAMPLE",
                        "优先级": 0,
                    }
                ]
            )

        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="企业清单")
            ws = writer.sheets["企业清单"]
            ws.column_dimensions["A"].width = 40
            ws.column_dimensions["B"].width = 24
            ws.column_dimensions["C"].width = 10
            # 信用代码整列设为文本格式
            for row in ws.iter_rows(min_row=2, min_col=2, max_col=2):
                for cell in row:
                    cell.number_format = "@"
        output.seek(0)
        return output
