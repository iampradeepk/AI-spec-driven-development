from fastapi import APIRouter

from app.domains.artifact_routes import router as artifact_router
from app.domains.feature_routes import router as feature_router
from app.domains.generation_routes import router as generation_router
from app.domains.projects.routes import router as project_router
from app.domains.source_routes import router as source_router
from app.domains.workflow_routes import router as workflow_router

api_router = APIRouter()
api_router.include_router(artifact_router)
api_router.include_router(project_router)
api_router.include_router(feature_router)
api_router.include_router(source_router)
api_router.include_router(workflow_router)
api_router.include_router(generation_router)
