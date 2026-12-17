# 搜索供应商与结果表/详情表的映射，新增供应商时在此登记
PROVIDER_TABLES: dict[str, dict[str, str]] = {
    "百度千帆": {
        "result": "qianfan_result",
        "detail": "qianfan_result_detail",
    },
    "深度求索": {
        "result": "deepseek_result",
        "detail": "deepseek_result_detail",
    },
}
