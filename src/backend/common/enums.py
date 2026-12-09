from enum import IntEnum as SourceIntEnum
from enum import StrEnum as SourceStrEnum
from typing import Any


class _EnumBase:
    """枚举基类，提供通用方法"""

    @classmethod
    def get_member_keys(cls) -> list[str]:
        """获取枚举成员名称列表"""
        return list(cls.__members__.keys())

    @classmethod
    def get_member_values(cls) -> list:
        """获取枚举成员值列表"""
        return [item.value for item in cls.__members__.values()]

    @classmethod
    def get_member_dict(cls) -> dict[str, Any]:
        """获取枚举成员字典"""
        return {name: item.value for name, item in cls.__members__.items()}

class IntEnum(_EnumBase, SourceIntEnum):
    """整型枚举基类"""

class StrEnum(_EnumBase, SourceStrEnum):
    """字符串枚举基类"""
    
class DataBaseType(StrEnum):
    """数据库类型"""

    mysql = 'mysql'
    postgresql = 'postgresql'
    sqlite = 'sqlite'
    