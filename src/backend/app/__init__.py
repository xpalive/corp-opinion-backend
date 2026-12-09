from fastapi import APIRouter

from backend.app.company.company_router import router as company_router

v1 = APIRouter(prefix='')

v1.include_router(company_router)