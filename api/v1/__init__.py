from fastapi import APIRouter
from api.v1.brief import router as brief_router
from api.v1.plan import router as plan_router
from api.v1.qa import router as qa_router
from api.v1.tickets import router as tickets_router

api_router = APIRouter()
api_router.include_router(brief_router)
api_router.include_router(plan_router)
api_router.include_router(qa_router)
api_router.include_router(tickets_router)
