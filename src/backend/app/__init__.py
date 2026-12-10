from fastapi import APIRouter

from backend.app.company.company_router import router as company_router

router = APIRouter(prefix='')

router.include_router(company_router)