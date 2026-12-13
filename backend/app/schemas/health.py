from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    storage: Literal["ready", "unavailable"]
    simulations_count: int = 0
