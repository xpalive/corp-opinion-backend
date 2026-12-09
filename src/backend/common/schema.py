from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_serializer


class SchemaBase(BaseModel):
    """基础模型配置"""

    model_config = ConfigDict(
        use_enum_values=True
    )

    @field_serializer("*")
    def serialize_datetime(self, value):
        if isinstance(value, datetime):
            if value.tzinfo is not None and value.tzinfo != timezone.tz_info:
                return timezone.to_str(timezone.from_datetime(value))
            return timezone.to_str(value)
        return value

    @field_serializer('id', check_fields=False)
    def serialize_id(self, value: int) -> str | int:
        if self.model_config.get('from_attributes'):
            return str(value)
        return value    