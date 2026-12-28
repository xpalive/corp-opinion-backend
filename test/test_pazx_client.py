import logging

import pytest

from backend.app.remote.pazx.pazx_client import PazxClient
from backend.core.conf import settings

CORP_KEY = "91320000050288305P"

logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_ic_base_by_corp_key():
    company = await PazxClient().ic_base_by_corp_key(CORP_KEY)
    assert company is not None
    assert company.credit_no == CORP_KEY
    logger.info("企业信息：%s", company.model_dump())


@pytest.mark.asyncio
async def test_ic_base_by_corp_key_loop():
    client = PazxClient()
    for index in range(3):
        company = await client.ic_base_by_corp_key(CORP_KEY)
        assert company is not None
        assert company.credit_no == CORP_KEY
        logger.info("第 %d 次请求成功：%s", index + 1, company.company_name)


@pytest.mark.asyncio
async def test_ic_base_by_corp_key_disabled(monkeypatch):
    monkeypatch.setattr(settings, "PAZX_API_ENABLED", False)
    company = await PazxClient().ic_base_by_corp_key(CORP_KEY)
    assert company is None
