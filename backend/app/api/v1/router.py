from fastapi import APIRouter

from app.api.v1.assets import router as assets_router
from app.api.v1.benchmarks import router as benchmarks_router
from app.api.v1.health import router as health_router
from app.api.v1.optimization import router as optimization_router
from app.api.v1.simulations import router as simulations_router
from app.api.v1.stress_test import router as stress_test_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(assets_router)
api_router.include_router(simulations_router)
api_router.include_router(optimization_router)
api_router.include_router(stress_test_router)
api_router.include_router(benchmarks_router)
