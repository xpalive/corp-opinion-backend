from datetime import datetime, timedelta, timezone
from io import BytesIO

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.company.company_model import Company, CompanyNameUpdateResult
from backend.app.company.company_repository import CompanyRepository
from backend.app.company.company_schema import CompanyParam, CompanyQueryParam
from backend.app.remote.pazx.pazx_client import PazxClient
from backend.common.pagination import PageData, PaginationParam
from backend.core.conf import settings
from backend.database.db import open_db_session, open_db_transaction
from backend.utils.utils import orm_mapper, page_mapper

# 企业名称远程更新的最小间隔
REMOTE_UPDATE_INTERVAL = timedelta(hours=8)


class CompanyService:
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

        # 过滤统一社会信用代码重复的数据，保留第一条
        df = df.drop_duplicates(subset=["company_credit_code"], keep="first")

        return df.to_dict("records")

    async def batch_insert_company(
        self,
        db: AsyncSession,
        data_list: list[dict],
        data_owner: str,
        chunk_size: int = 500,
    ):
        rep = CompanyRepository(db)
        # 分批插入，避免单条 SQL 参数过多/语句过大
        for start in range(0, len(data_list), chunk_size):
            await rep.onConflictDoUpdateValues(
                data_list[start : start + chunk_size], data_owner
            )

    async def del_company(self, db: AsyncSession, id: int) -> int:
        return await CompanyRepository(db).del_company(id)

    async def batch_delete(self, db: AsyncSession, ids: list[int]) -> int:
        return await CompanyRepository(db).del_companies(ids)

    async def create(self, db: AsyncSession, param: CompanyParam) -> int:
        obj = await CompanyRepository(db).add(**param.model_dump())
        return obj.id

    async def update(
        self, db: AsyncSession, id: int, param: CompanyParam
    ) -> None:
        try:
            await CompanyRepository(db).update(id, **param.model_dump())
        except IntegrityError as e:
            # 唯一索引 uq_company_code_owner (company_credit_code, data_owner) 冲突
            # PostgreSQL 唯一索引或主键冲突 编码 23505
            if getattr(getattr(e, "orig", None), "sqlstate", None) != "23505":
                raise
            raise ValueError(
                "数据重复：目标数据归属下已存在相同统一社会信用代码的企业"
            ) from e

    async def update_name_by_credit_code(
        self, db: AsyncSession, company_credit_code: str, company_name: str
    ) -> int:
        return await CompanyRepository(db).update_name_by_credit_code(
            company_credit_code.strip(), company_name.strip()
        )

    async def remote_update_name(self, company_id: int) -> CompanyNameUpdateResult:
        """调用平安征信远程更新企业名称：只按统一社会信用代码更新，8 小时内跳过"""
        if not settings.PAZX_API_ENABLED:
            raise ValueError("远程更新未开启，请检查平安征信配置")
        # 读事务用完即释放，远程调用不占用数据库连接
        async with open_db_session() as db:
            company = await CompanyRepository(db).get_by_id(company_id)
            if not company:
                raise ValueError("企业不存在")
            credit_code = company.company_credit_code
            company_name = company.company_name
            update_time = company.update_time
        if datetime.now(timezone.utc) - update_time < REMOTE_UPDATE_INTERVAL:
            return CompanyNameUpdateResult(
                updated=False,
                company_name=company_name,
                message="距上次更新时间不超过8小时，已跳过远程更新",
            )
        remote = await PazxClient().ic_base_by_corp_key(credit_code)
        if not remote or not remote.company_name:
            raise ValueError("未查询到远程企业信息")
        async with open_db_transaction() as db:
            await CompanyRepository(db).update_name_by_credit_code(
                credit_code, remote.company_name
            )
        return CompanyNameUpdateResult(
            updated=True,
            company_name=remote.company_name,
            message="企业名称更新成功",
        )

    async def paginated(
        self,
        db: AsyncSession,
        query: CompanyQueryParam,
        page_info: PaginationParam,
    ) -> PageData[Company]:
        rep = CompanyRepository(db)
        objs = await rep.paginated(query=query, page_info=page_info)
        count = await rep.count(query=query)
        return page_mapper.build_page_data(
            objs=objs, dto_cls=Company, pagination_param=page_info, total=count
        )

    async def list_all(
        self, db: AsyncSession, query: CompanyQueryParam | None = None
    ) -> list[Company]:
        records = await CompanyRepository(db).list_all(query=query)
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
