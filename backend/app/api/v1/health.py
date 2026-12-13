from fastapi import APIRouter

from app.core.config import settings
from app.schemas.health import HealthResponse
from app.storage.local_store import LocalJSONStore

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Estado del backend y caché local")
def health_check() -> HealthResponse:
    store = LocalJSONStore(settings.data_path)
    storage_ok = store.check_health()
    return HealthResponse(
        status="ok" if storage_ok else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        storage="ready" if storage_ok else "unavailable",
        simulations_count=store.count_simulations() if storage_ok else 0,
    )
