# src/backend/main.py
from fastapi import FastAPI
from web.routers import all_routers

# 必须使用小写的 app，除非你在启动命令中做了相应修改
app = FastAPI()

# 注册所有路由
for router in all_routers:
    app.include_router(router)
