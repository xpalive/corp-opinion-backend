import asyncio
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.scheduled_task.scheduled_task_model import FailedCompany, TaskRuntime


def format_time(value: datetime | None = None) -> str:
    return (value or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")


class TaskRunContext:
    """任务执行上下文：向任务执行器提供进度回写与停止检查"""

    def __init__(
        self,
        runtime: TaskRuntime,
        stop_event: asyncio.Event,
        db: AsyncSession,
        dbtrans: AsyncSession,
    ):
        self.runtime = runtime
        self.stop_event = stop_event
        self.db = db
        self.dbtrans = dbtrans

    def stop_requested(self) -> bool:
        return self.stop_event.is_set()

    def set_current(
        self,
        index: int,
        total: int,
        company_name: str,
        model_name: str,
        prompt: str,
    ) -> None:
        self.runtime.total = total
        self.runtime.current_index = index
        self.runtime.current_company = company_name
        self.runtime.model_name = model_name
        self.runtime.prompt = prompt
        self.runtime.current_start_time = format_time()

    def mark_success(self) -> None:
        self.runtime.success_count += 1

    def mark_failed(self, company_name: str, reason: str) -> None:
        self.runtime.fail_count += 1
        self.runtime.failed_companies.append(
            FailedCompany(company_name=company_name, reason=reason)
        )
        # 失败明细最多保留最新 20 条，避免内存和运行日志无限增长
        if len(self.runtime.failed_companies) > 20:
            self.runtime.failed_companies = self.runtime.failed_companies[-20:]
