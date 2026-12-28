import json
import secrets
from functools import wraps

import httpx

from backend.app.remote.pazx.pazx_model import (
    PazxCompanyBase,
    PazxIcBase,
    PazxResult,
)
from backend.core.conf import settings
from backend.utils.aes_utils import AESUtils
from backend.utils.rsa_utils import RSAUtils


def _to_pem(key: str, key_type: str) -> str:
    """将配置中的裸 Base64 密钥转为 PEM 格式"""
    if "-----BEGIN" in key:
        return key
    lines = [key[i : i + 64] for i in range(0, len(key), 64)]
    body = "\n".join(lines)
    return f"-----BEGIN {key_type}-----\n{body}\n-----END {key_type}-----"


def _enabled(method):
    """远程接口开关关闭时直接返回 None，不发起请求"""

    @wraps(method)
    async def wrapper(self, *args, **kwargs):
        if not settings.PAZX_API_ENABLED:
            return None
        return await method(self, *args, **kwargs)

    return wrapper


class PazxClient:
    """平安征信远程接口调用（请求/响应使用 AES-ECB 加密，AES 密钥使用 RSA 加密传输）"""

    def __init__(self) -> None:
        self._url = (
            settings.PAZX_API_ADDRESS.rstrip("/")
            + "/"
            + settings.PAZX_API_IC_BASE_URL.lstrip("/")
        )
        self._public_key = _to_pem(
            settings.PAZX_API_PUBLIC_KEY, "PUBLIC KEY"
        )
        self._private_key = _to_pem(
            settings.PAZX_API_PRIVATE_KEY, "PRIVATE KEY"
        )

    async def _post(self, body: dict) -> dict:
        aes_key = secrets.token_hex(8)
        try:
            encrypted_key = RSAUtils.encrypt_pkcs1v15(aes_key, self._public_key)
        except Exception as e:
            raise ValueError("AES 密钥加密失败") from e
        request_data = AESUtils.encrypt(json.dumps(body, ensure_ascii=False), aes_key)
        headers = {
            "Content-Type": "application/json",
            "Authorization": settings.PAZX_API_AUTHORIZATION,
            "appid": settings.PAZX_API_APPID,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                self._url,
                json={"encrypted": encrypted_key, "requestData": request_data},
                headers=headers,
            )
            resp.raise_for_status()
            response_body = resp.json()

        try:
            response_aes_key = RSAUtils.decrypt_pkcs1v15(
                response_body["encrypted"], self._private_key
            )
        except Exception as e:
            raise ValueError("响应的 AES 密钥解密失败") from e
        try:
            response_data = AESUtils.decrypt(
                response_body["requestData"], response_aes_key
            )
        except Exception as e:
            raise ValueError("响应的数据解密失败") from e
        return json.loads(response_data)

    @_enabled
    async def ic_base_by_corp_key(
        self, corp_key: str
    ) -> PazxCompanyBase | None:
        """根据统一社会信用代码获取企业基本信息，未启用远程搜索时返回 None"""
        result = PazxResult[PazxIcBase].model_validate(
            await self._post({"corpKey": corp_key})
        )
        if result.code != 200:
            raise ValueError(result.message or "平安征信接口返回异常")
        if not result.data or not result.data.ods_pazx_opt_company_base:
            return None
        return result.data.ods_pazx_opt_company_base
