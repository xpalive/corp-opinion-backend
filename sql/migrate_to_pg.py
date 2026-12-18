"""将 SQLite demo.db 的表结构和数据迁移到 PostgreSQL（幂等执行）。

用法：
    python sql/migrate_to_pg.py --host 192.168.12.52 --port 5432 \
        --user co_dev --password codev123456 --database corp_opinion_dev
"""

import argparse
import asyncio
import sqlite3
from datetime import date
from pathlib import Path

import asyncpg

SQL_DIR = Path(__file__).resolve().parent
SQLITE_PATH = SQL_DIR.parent / "demo.db"
TABLE_ORDER = [
    "data_owner",
    "company",
    "ai_provider",
    "cron_expression",
    "prompt",
    "tag",
    "sub_tag",
    "scheduled_task",
    "qianfan_result",
    "qianfan_result_detail",
    "deepseek_result",
    "deepseek_result_detail",
]


async def migrate(host: str, port: int, user: str, password: str, database: str):
    conn = await asyncpg.connect(
        host=host, port=port, user=user, password=password, database=database
    )
    try:
        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            await conn.execute(sql_file.read_text(encoding="utf-8"))
        print(f"表结构已初始化：{database}")

        sqlite_conn = sqlite3.connect(SQLITE_PATH)
        sqlite_conn.row_factory = sqlite3.Row
        for table in TABLE_ORDER:
            rows = sqlite_conn.execute(f"SELECT * FROM {table}").fetchall()
            if not rows:
                continue
            pg_columns = await conn.fetch(
                """
                SELECT column_name, data_type FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = $1
                """,
                table,
            )
            column_types = {row["column_name"]: row["data_type"] for row in pg_columns}
            columns = [c for c in rows[0].keys() if c in column_types]
            placeholders = ", ".join(f"${i + 1}" for i in range(len(columns)))
            sql = (
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders}) "
                "ON CONFLICT DO NOTHING"
            )
            values = []
            for row in rows:
                record = []
                for col in columns:
                    value = row[col]
                    if value is not None and column_types[col] == "boolean":
                        value = bool(value)
                    elif value is not None and column_types[col] == "date":
                        value = date.fromisoformat(str(value)[:10])
                    record.append(value)
                values.append(tuple(record))
            await conn.executemany(sql, values)
            await conn.execute(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 1), true)"
            )
            print(f"{table}: 迁移 {len(values)} 条")
        sqlite_conn.close()
    finally:
        await conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--user", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--database", required=True)
    args = parser.parse_args()
    asyncio.run(migrate(args.host, args.port, args.user, args.password, args.database))


if __name__ == "__main__":
    main()
