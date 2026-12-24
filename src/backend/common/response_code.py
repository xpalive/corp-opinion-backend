# dataclasses 类似 Lombok
import dataclasses
from enum import Enum


class CustomCodeBase(Enum):
    """自定义状态码基类"""

    # @property 将方法伪装成属性 可以直接读
    @property
    def code(self) -> int:
        """获取状态码"""
        return self.value[0]

    @property
    def msg(self) -> str:
        """获取状态码信息"""
        message = self.value[1]
        return message


class CustomResponseCode(CustomCodeBase):
    """自定义响应状态码"""

    HTTP_200 = (200, "response.success")
    HTTP_400 = (400, "response.error")
    HTTP_500 = (500, "response.server_error")


# dataclasses 类似 Lombok
@dataclasses.dataclass
class CustomResponse:
    """
    提供开放式响应状态码，而不是枚举，如果你想自定义响应信息，这可能很有用

    支持直接传入 CustomResponseCode 枚举，例如：
    CustomResponse(code=CustomResponseCode.HTTP_400, msg="参数错误")
    """

    code: int | CustomResponseCode
    msg: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.code, CustomResponseCode):
            response_code = self.code
            self.code = response_code.code
            if not self.msg:
                self.msg = response_code.msg
