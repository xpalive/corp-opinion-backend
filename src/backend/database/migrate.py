"""数据库迁移执行器（Flyway 风格）

脚本命名规范：V{版本}__{描述}.sql，例如：
    V001__init.sql
    V002__add_agent_table.sql

版本按数字顺序执行，已执行记录保存在 schema_migration 表；已执行脚本不允许修改
（启动时会校验 checksum），后续数据库变更请新增版本脚本。
"""

import asyncio
import hashlib
import logging
import re
import time
from dataclasses import dataclass
from pathlib import Path

import asyncpg

from backend.core.conf import settings
from backend.core.path_conf import BASE_PATH

logger = logging.getLogger(__name__)

# 部署后项目根目录为 /app，BASE_PATH 为 /app/src/backend
MIGRATIONS_DIR = BASE_PATH.parents[1] / "migrations"
MIGRATION_LOCK_ID = 2026122201
SCRIPT_PATTERN = re.compile(
    r"^V(?P<version>\d+(?:[._]\d+)*)__(?P<description>.+)\.sql$"
)

CREATE_MIGRATION_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS schema_migration (
  version TEXT PRIMARY KEY,
  description TEXT NOT NULL,
  script TEXT NOT NULL,
  checksum TEXT NOT NULL,
  executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  execution_ms INTEGER NOT NULL DEFAULT 0
);
"""


@dataclass(frozen=True)
class MigrationScript:
    version: str
    version_key: tuple[int, ...]
    description: str
    script: str
    path: Path
    checksum: str
    sql: str


def _load_migrations(migrations_dir: Path = MIGRATIONS_DIR) -> list[MigrationScript]:
    if not migrations_dir.is_dir():
        raise FileNotFoundError(f"迁移脚本目录不存在：{migrations_dir}")

    scripts: list[MigrationScript] = []
    seen_version_keys: dict[tuple[int, ...], str] = {}
    for path in sorted(migrations_dir.glob("*.sql")):
        match = SCRIPT_PATTERN.match(path.name)
        if not match:
            raise ValueError(
                f"迁移脚本命名不符合 V{{版本}}__{{描述}}.sql 规范：{path.name}"
            )
        version = match.group("version")
        version_key = tuple(int(part) for part in re.split(r"[._]", version))
        if version_key in seen_version_keys:
            raise ValueError(
                f"迁移脚本版本重复：{seen_version_keys[version_key]} 与 {path.name}"
            )
        seen_version_keys[version_key] = path.name

        sql = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        scripts.append(
            MigrationScript(
                version=version,
                version_key=version_key,
                description=match.group("description").replace("_", " "),
                script=path.name,
                path=path,
                checksum=hashlib.sha256(sql.encode("utf-8")).hexdigest(),
                sql=sql,
            )
        )

    scripts.sort(key=lambda item: item.version_key)
    return scripts


async def run_migrations(
    migrations_dir: Path = MIGRATIONS_DIR,
) -> list[str]:
    """执行所有未应用的迁移脚本，返回本次执行的脚本文件名列表"""
    scripts = _load_migrations(migrations_dir)
    conn = await asyncpg.connect(
        host=settings.DATABASE_HOST,
        port=settings.DATABASE_PORT,
        user=settings.DATABASE_USER,
        password=settings.DATABASE_PASSWORD,
        database=settings.DATABASE_SCHEMA,
    )
    executed: list[str] = []
    try:
        await conn.execute("SELECT pg_advisory_lock($1)", MIGRATION_LOCK_ID)
        try:
            await conn.execute(CREATE_MIGRATION_TABLE_SQL)
            rows = await conn.fetch(
                "SELECT version, script, checksum FROM schema_migration"
            )
            applied = {row["version"]: row for row in rows}

            for item in scripts:
                row = applied.get(item.version)
                if row:
                    if row["checksum"] != item.checksum:
                        raise RuntimeError(
                            f"迁移脚本校验和不一致：{item.script}，"
                            "已执行的迁移脚本不允许修改，请新增迁移脚本"
                        )
                    continue

                start = time.perf_counter()
                async with conn.transaction():
                    await conn.execute(item.sql)
                    elapsed_ms = int((time.perf_counter() - start) * 1000)
                    await conn.execute(
                        """
                        INSERT INTO schema_migration
                          (version, description, script, checksum, execution_ms)
                        VALUES ($1, $2, $3, $4, $5)
                        """,
                        item.version,
                        item.description,
                        item.script,
                        item.checksum,
                        elapsed_ms,
                    )
                executed.append(item.script)
                logger.info("已执行数据库迁移：%s (%d ms)", item.script, elapsed_ms)
        finally:
            await conn.execute("SELECT pg_advisory_unlock($1)", MIGRATION_LOCK_ID)
    finally:
        await conn.close()
    return executed


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    executed = asyncio.run(run_migrations())
    if executed:
        logger.info("数据库迁移完成，共执行 %d 个脚本", len(executed))
    else:
        logger.info("数据库已是最新，无需迁移")


if __name__ == "__main__":
    main()
