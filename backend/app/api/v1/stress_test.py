from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.stress_test import (
    StressBatteryRequest,
    StressBatteryResponse,
    StressScenarioPresetResponse,
    StressTestRequest,
    StressTestResponse,
)
from app.services.market_data import (
    MarketDataUpstreamError,
    TickerNotFoundError,
    default_market_data_provider,
)
from app.services.simulation_service import InsufficientHistoricalDataError
from app.services.stress_test_service import StressTestService

router = APIRouter(prefix="/stress-test", tags=["stress-test"])


def get_stress_test_service() -> StressTestService:
    return StressTestService(provider=default_market_data_provider)


DbSession = Annotated[Session, Depends(get_db)]
StressTestServiceDep = Annotated[StressTestService, Depends(get_stress_test_service)]


@router.get(
    "/presets",
    response_model=list[StressScenarioPresetResponse],
    summary="Listar escenarios históricos de crisis predefinidos",
)
def list_stress_presets(service: StressTestServiceDep) -> list[StressScenarioPresetResponse]:
    return service.list_presets()


@router.post(
    "/run",
    response_model=StressTestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ejecutar prueba de estrés (crisis histórica o escenario personalizado)",
)
def run_stress_test_endpoint(
    payload: StressTestRequest,
    db: DbSession,
    service: StressTestServiceDep,
) -> StressTestResponse:
    try:
        return service.run_single_stress_test(db=db, request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/run-all-presets",
    response_model=StressBatteryResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluar batería completa de las 5 crisis históricas sobre la cartera",
)
def run_all_presets_endpoint(
    payload: StressBatteryRequest,
    db: DbSession,
    service: StressTestServiceDep,
) -> StressBatteryResponse:
    try:
        return service.run_all_presets(db=db, request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
