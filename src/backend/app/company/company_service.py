from io import BytesIO

import pandas as pd
from fastapi import UploadFile

from backend.app.company.company_repository import CompanyRepository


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

    async def batch_insert_company(self, data_list: list[dict],data_owner: str):
        await self.rep.onConflictDoUpdateValues(data_list,data_owner)