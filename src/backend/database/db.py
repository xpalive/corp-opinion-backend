import sys
from collections.abc import AsyncGenerator, Mapping
from contextlib import AbstractAsyncContextManager
from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from backend.common.enums import DataBaseType
from backend.core.conf import settings


def get_database_url(*, unittest: bool = False, with_database: bool = True) -> URL:
    """
    创建数据库链接

    :param unittest: 是否用于单元测试
    :param with_database: 是否包含数据库名（创建数据库时不需要）
    :return:
    """
    if(settings.DATABASE_TYPE == DataBaseType.sqlite):
        url = URL.create(
            drivername=settings.DATABASE_DRIVERNAME,
            database=settings.DATABASE_URL
        )
    else:    
        url = URL.create(
            drivername=settings.DATABASE_URL,
            username=settings.DATABASE_USER,
            password=settings.DATABASE_PASSWORD,
            host=settings.DATABASE_HOST,
            port=settings.DATABASE_PORT,
            database=settings.DATABASE_SCHEMA,
        )
    return url


def create_database_async_engine(url: str | URL) -> AsyncEngine:
    """
    创建数据库异步引擎

    :param url: 数据库连接地址
    :return:
    """
    try:
        return create_async_engine(
            url,
            echo=settings.DATABASE_ECHO,
            echo_pool=settings.DATABASE_POOL_ECHO,
            future=True,
            # 中等并发
            pool_size=10,  # 低：- 高：+
            max_overflow=20,  # 低：- 高：+
            pool_timeout=30,  # 低：+ 高：-
            pool_recycle=3600,  # 低：+ 高：-
            pool_pre_ping=True,  # 低：False 高：True
            pool_use_lifo=False,  # 低：False 高：True
        )
    except Exception as e:
        print(f"数据库连接失败 {e}")
        sys.exit()


class DatabaseAsyncSessionMaker:
    """按数据源名选择对应的 async_sessionmaker"""

    # **`__init__`**：实例化的时候执行，`obj = Class(...)`，只在新建对象时跑一次，用来初始化实例属性。
    def __init__(self, makers: Mapping[str, async_sessionmaker[AsyncSession]]) -> None:
        if "default" not in makers:
            raise ValueError("会话工厂必须包含 default 数据源")
        self._makers = dict(makers)

    def _get_maker(self, source: str) -> async_sessionmaker[AsyncSession]:
        """
        获取指定数据源的会话工厂

        :param source: 数据源名称
        :return:
        """
        try:
            return self._makers[source]
        except KeyError as e:
            raise ValueError(f"未知数据库数据源: {source}") from e

    # 指定了默认参数default
    # **`__call__`**：对象后面加括号 `obj(...)` 的时候执行，不是实例化，是把实例当成函数调用，可以反复跑。
    def __call__(self, source: str = "default", **kwargs: Any) -> AsyncSession:
        """
        创建数据库会话

        :param source: 数据源名称
        :return:
        """
        return self._get_maker(source)(**kwargs)

    # 指定了默认参数default
    def begin(
        self, source: str = "default"
    ) -> AbstractAsyncContextManager[AsyncSession]:
        """
        创建会话并开启事务，退出时提交并关闭

        :param source: 数据源名称
        :return:
        """
        return self._get_maker(source).begin()


def create_database_async_session(
    async_engine: AsyncEngine,
    *,
    source_binds: Mapping[str, AsyncEngine] | None = None,
) -> DatabaseAsyncSessionMaker:
    """
    创建支持命名数据源的数据库异步会话

    :param async_engine: 默认数据源异步引擎
    :param source_binds: 额外数据源异步引擎
    :return:
    """
    engines = dict(source_binds or {})
    engines.setdefault("default", async_engine)

    # 会调用 __call__ 方法
    # 通过 for 来构造一个Mapping[str, async_sessionmaker[AsyncSession]]实例对象，传入DatabaseAsyncSessionMaker构造方法来构造DatabaseAsyncSessionMaker实例
    return DatabaseAsyncSessionMaker(
        # 循环构造参数
        # engines字典的key作为新字典的key
        # engines字典的value，作为字典的方法参数构造新的value-> async_sessionmaker[AsyncSession]
        {
            
            source: async_sessionmaker(
                bind=engine, autoflush=False, expire_on_commit=False
            )
            for source, engine in engines.items()
        }
    )


async_engine = create_database_async_engine(get_database_url())

_database_engines: dict[str, AsyncEngine] = {"default": async_engine}

for source, url in settings.DATABASE_SOURCES.items():
    if not source or source == "default":
        raise ValueError("DATABASE_SOURCES 数据源名称不能为空且不能为 default")
    _database_engines[source] = create_database_async_engine(url)

async_db_session = create_database_async_session(
    async_engine=async_engine, source_binds=_database_engines
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取默认数据源会话"""
    async with async_db_session() as session:
        yield session


async def get_db_transaction() -> AsyncGenerator[AsyncSession, None]:
    """获取默认数据源事务会话"""
    async with async_db_session.begin() as session:
        yield session


# Session Annotated
type CurrentSession = Annotated[AsyncSession, Depends(get_db)]
# `scope="function"` 让事务收尾紧跟业务函数，在回包之前完成。
type CurrentSessionTransaction = Annotated[
    AsyncSession, Depends(get_db_transaction, scope="function")
]
