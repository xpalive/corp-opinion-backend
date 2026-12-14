from fastapi import APIRouter

from backend.app.company.company_router import router as company_router
from backend.app.data_owner.data_owner_router import router as data_owner_router
from backend.app.tag.tag_router import router as tag_router

router = APIRouter(prefix='')

router.include_router(company_router)
router.include_router(data_owner_router)
router.include_router(tag_router)