from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.benchmark import BenchmarkRequest, BenchmarkResponse, SystemInfoResponse
from app.services.benchmark_service import BenchmarkService
from app.services.market_data import (
    MarketDataUpstreamError,
    TickerNotFoundError,
    default_market_data_provider,
)
from app.services.simulation_service import InsufficientHistoricalDataError

router = APIRouter(prefix="/benchmarks", tags=["benchmarks"])


def get_benchmark_service() -> BenchmarkService:
    return BenchmarkService(provider=default_market_data_provider)


DbSession = Annotated[Session, Depends(get_db)]
BenchmarkServiceDep = Annotated[BenchmarkService, Depends(get_benchmark_service)]


@router.get(
    "/system-info",
    response_model=SystemInfoResponse,
    summary="Información de núcleos CPU y entorno de ejecución",
)
def get_system_info_endpoint(service: BenchmarkServiceDep) -> SystemInfoResponse:
    return service.get_system_info()


@router.post(
    "/run",
    response_model=BenchmarkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ejecutar benchmark de paralelismo y comparativa entre algoritmos",
)
def run_benchmark_endpoint(
    payload: BenchmarkRequest,
    db: DbSession,
    service: BenchmarkServiceDep,
) -> BenchmarkResponse:
    try:
        return service.run_benchmark(db=db, request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
