import asyncio
import json
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from backend.app.scheduled_task.scheduled_task_model import TaskRuntime
from backend.app.scheduled_task.scheduled_task_runtime import (
    TaskRunContext,
    format_time,
)
from backend.app.scheduled_task.tasks.registry import get_task_registry
from backend.database.db import open_db_session


def _build_cron_trigger(expression: str) -> CronTrigger:
    """将 5/6/7 段 Cron 表达式（第 1 段为秒，末段为年，可带 ?）转为 CronTrigger"""
    fields = expression.split()
    if len(fields) not in (5, 6, 7):
        raise ValueError(f"不支持的 Cron 表达式：{expression}")
    if len(fields) == 5:
        fields = ["0", *fields]
    if len(fields) == 6:
        fields.append("*")
    second, minute, hour, day, month, day_of_week, year = [
        field.replace("?", "*") for field in fields
    ]
    kwargs = {
        "second": second,
        "minute": minute,
        "hour": hour,
        "day": day,
        "month": month,
        "day_of_week": day_of_week,
        "timezone": datetime.now().astimezone().tzinfo,
    }
    if year != "*":
        kwargs["year"] = year
    return CronTrigger(**kwargs)


class TaskScheduler:
    """定时任务调度器：管理 APScheduler 任务与内存运行快照"""

    def __init__(self):
        self._scheduler: AsyncIOScheduler | None = None
        self._runtimes: dict[int, TaskRuntime] = {}
        self._stop_events: dict[int, asyncio.Event] = {}
        self._tasks: set[asyncio.Task] = set()

    def start(self) -> None:
        if self._scheduler:
            return
        self._scheduler = AsyncIOScheduler(
            timezone=datetime.now().astimezone().tzinfo
        )
        self._scheduler.start()

    def shutdown(self) -> None:
        if not self._scheduler:
            return
        self._scheduler.shutdown(wait=False)
        self._scheduler = None

    def get_runtime(self, task_id: int) -> TaskRuntime:
        runtime = self._runtimes.get(task_id)
        if not runtime:
            return TaskRuntime(task_id=task_id)
        return runtime.model_copy(deep=True)

    def start_task(self, task_id: int, cron_expression: str) -> None:
        self.start()
        assert self._scheduler
        try:
            trigger = _build_cron_trigger(cron_expression)
            job = self._scheduler.add_job(
                self._run_job,
                trigger=trigger,
                args=[task_id],
                id=str(task_id),
                replace_existing=True,
                max_instances=10,
            )
        except ValueError as e:
            raise ValueError(f"定时策略无效：{e}") from e
        runtime = self._runtimes.setdefault(task_id, TaskRuntime(task_id=task_id))
        runtime.status = "waiting"
        runtime.next_run_time = format_time(job.next_run_time)
        self._stop_events[task_id] = asyncio.Event()

    def stop_task(self, task_id: int) -> None:
        self._remove_job(task_id)
        runtime = self._runtimes.get(task_id)
        if not runtime:
            return
        runtime.next_run_time = None
        if runtime.status == "running":
            # 运行中采用协作式停止，等当前企业调用完成后退出循环
            stop_event = self._stop_events.get(task_id)
            if stop_event:
                stop_event.set()
            return
        runtime.status = "stopped"

    def interrupt_task(self, task_id: int) -> None:
        """中断当前正在执行的任务"""
        runtime = self._runtimes.get(task_id)
        if not runtime or runtime.status == "stopped":
            raise ValueError("当前任务未启动")
        if runtime.status == "waiting":
            raise ValueError("当前任务处于等待中，尚未开始执行")
        stop_event = self._stop_events.get(task_id)
        if stop_event:
            stop_event.set()

    def trigger_task(self, task_id: int) -> None:
        """手动触发立即执行一次；正在运行中时快速失败"""
        runtime = self._runtimes.get(task_id)
        if not runtime:
            runtime = TaskRuntime(task_id=task_id)
            self._runtimes[task_id] = runtime
        if runtime.status == "running":
            raise ValueError("任务正在运行中，无法立即执行")
        stop_event = asyncio.Event()
        self._stop_events[task_id] = stop_event
        # 先同步标记为运行中，避免并发触发或到点触发重复执行
        self._begin_round(runtime)
        task = asyncio.create_task(self._execute(task_id, stop_event))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def remove_task(self, task_id: int) -> None:
        self.stop_task(task_id)
        self._runtimes.pop(task_id, None)
        self._stop_events.pop(task_id, None)

    def _remove_job(self, task_id: int) -> None:
        if not self._scheduler:
            return
        job = self._scheduler.get_job(str(task_id))
        if job:
            job.remove()

    async def _run_job(self, task_id: int) -> None:
        runtime = self._runtimes.get(task_id)
        if not runtime:
            return
        if runtime.status == "running":
            # 上一轮未结束，本次触发直接跳过
            runtime.skipped_at = format_time()
            return
        stop_event = asyncio.Event()
        self._stop_events[task_id] = stop_event
        self._begin_round(runtime)
        await self._execute(task_id, stop_event)

    async def _execute(self, task_id: int, stop_event: asyncio.Event) -> None:
        runtime = self._runtimes.get(task_id)
        if not runtime:
            return
        try:
            # 局部导入避免 scheduler 与 service 循环导入
            from backend.app.scheduled_task.scheduled_task_service import (
                ScheduledTaskService,
            )

            async with open_db_session() as db:
                task = await ScheduledTaskService().get_execution_task(db, task_id)
            if not task or not task.enabled:
                self._remove_job(task_id)
                runtime.status = "stopped"
                runtime.next_run_time = None
                return
            definition = get_task_registry().get(task.task_type)
            if not definition or not definition.runner:
                runtime.error = "不支持的任务类型"
                return
            try:
                config = definition.config_model.model_validate(
                    json.loads(task.config or "{}")
                )
                ctx = TaskRunContext(runtime=runtime, stop_event=stop_event)
                await definition.runner(config, ctx)
            except Exception as e:  # noqa: BLE001
                runtime.error = str(e)
        except Exception as e:  # noqa: BLE001
            runtime = self._runtimes.get(task_id)
            if runtime:
                runtime.error = str(e)
        finally:
            self._finish_round(task_id, stop_event)

    def _begin_round(self, runtime: TaskRuntime) -> None:
        runtime.status = "running"
        runtime.next_run_time = None
        runtime.total = 0
        runtime.current_index = 0
        runtime.current_company = ""
        runtime.model_name = ""
        runtime.prompt = ""
        runtime.current_start_time = None
        runtime.round_start_time = format_time()
        runtime.round_end_time = None
        runtime.success_count = 0
        runtime.fail_count = 0
        runtime.failed_companies = []
        runtime.error = None

    def _finish_round(self, task_id: int, stop_event: asyncio.Event) -> None:
        runtime = self._runtimes.get(task_id)
        if not runtime:
            return
        runtime.round_end_time = format_time()
        runtime.total = 0
        runtime.current_index = 0
        runtime.current_company = ""
        runtime.model_name = ""
        runtime.prompt = ""
        runtime.current_start_time = None
        job = self._scheduler.get_job(str(task_id)) if self._scheduler else None
        if stop_event.is_set():
            # 仅中断本次执行：若仍在调度计划中则回到等待状态，否则为已停止
            if job:
                runtime.status = "waiting"
                runtime.next_run_time = format_time(job.next_run_time)
            else:
                runtime.status = "stopped"
                runtime.next_run_time = None
            return
        if job:
            runtime.status = "waiting"
            runtime.next_run_time = format_time(job.next_run_time)
        else:
            runtime.status = "stopped"
            runtime.next_run_time = None


task_scheduler = TaskScheduler()
