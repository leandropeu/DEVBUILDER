from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.ai.router import router as ai_router
from app.modules.projects.router import router as projects_router
from app.modules.sandbox.router import router as sandbox_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(projects_router, prefix="/projects", tags=["projects"])
api_router.include_router(ai_router, prefix="/ai", tags=["ai"])
api_router.include_router(sandbox_router, prefix="/sandbox", tags=["sandbox"])
