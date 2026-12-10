# src/backend/main.py
from fastapi import FastAPI

from backend.app import router

# 必须使用小写的 app，除非你在启动命令中做了相应修改
app = FastAPI()

# 注册所有路由

app.include_router(router)
