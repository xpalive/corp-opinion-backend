import json
from typing import Any, ClassVar


class SecretMasker:
    """配置敏感信息打码与回填工具"""

    MASK: ClassVar[str] = "******"
    SENSITIVE_KEYS: ClassVar[frozenset[str]] = frozenset(
        {
            "api_key",
            "apikey",
            "secret",
            "api_secret",
            "access_token",
            "refresh_token",
            "password",
        }
    )

    @classmethod
    def is_sensitive_key(cls, key: str) -> bool:
        lowered = key.lower()
        return lowered in cls.SENSITIVE_KEYS or lowered.endswith(
            ("_api_key", "_secret", "_password", "_token")
        )

    @classmethod
    def mask_value(cls, value: str) -> str:
        if not value:
            return value
        if len(value) <= 16:
            return cls.MASK
        return f"{value[:1]}{cls.MASK}{value[-4:]}"

    @classmethod
    def mask_data(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return {
                key: (
                    cls.mask_value(value)
                    if isinstance(key, str)
                    and cls.is_sensitive_key(key)
                    and isinstance(value, str)
                    else cls.mask_data(value)
                )
                for key, value in data.items()
            }
        if isinstance(data, list):
            return [cls.mask_data(item) for item in data]
        return data

    @classmethod
    def restore_data(cls, new_data: Any, old_data: Any) -> Any:
        """将前端提交的打码值还原为原配置中的真实值"""
        if isinstance(new_data, dict):
            old_dict = old_data if isinstance(old_data, dict) else {}
            result = {}
            for key, value in new_data.items():
                old_value = old_dict.get(key)
                if (
                    isinstance(key, str)
                    and cls.is_sensitive_key(key)
                    and isinstance(value, str)
                    and cls.MASK in value
                    and isinstance(old_value, str)
                ):
                    result[key] = old_value
                else:
                    result[key] = cls.restore_data(value, old_value)
            return result
        if isinstance(new_data, list):
            old_list = old_data if isinstance(old_data, list) else []
            return [
                cls.restore_data(
                    item, old_list[index] if index < len(old_list) else None
                )
                for index, item in enumerate(new_data)
            ]
        return new_data

    @classmethod
    def mask_config(cls, config: str) -> str:
        """返回给前端前对 JSON 配置中的密钥字段打码"""
        try:
            data = json.loads(config)
        except (TypeError, ValueError):
            return config
        return json.dumps(cls.mask_data(data), ensure_ascii=False, indent=2)

    @classmethod
    def merge_masked_config(cls, new_config: str, old_config: str) -> str:
        """保存配置时合并打码字段，保留原真实密钥"""
        try:
            new_data = json.loads(new_config)
        except (TypeError, ValueError):
            return new_config
        try:
            old_data = json.loads(old_config)
        except (TypeError, ValueError):
            old_data = None
        merged = cls.restore_data(new_data, old_data)
        return json.dumps(merged, ensure_ascii=False, indent=2)
