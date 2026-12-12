from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.optimization import (
    BacktrackingRequest,
    BacktrackingResponse,
    CompareOptimizationRequest,
    CompareOptimizationResponse,
    LasVegasRequest,
    LasVegasResponse,
)
from app.services.market_data import (
    MarketDataUpstreamError,
    TickerNotFoundError,
    default_market_data_provider,
)
from app.services.optimization_service import OptimizationService
from app.services.simulation_service import InsufficientHistoricalDataError

router = APIRouter(prefix="/optimization", tags=["optimization"])


def get_optimization_service() -> OptimizationService:
    return OptimizationService(provider=default_market_data_provider)


DbSession = Annotated[Session, Depends(get_db)]
OptimizationServiceDep = Annotated[OptimizationService, Depends(get_optimization_service)]


@router.post(
    "/backtracking",
    response_model=BacktrackingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Optimizar cartera mediante Backtracking con poda",
)
def run_backtracking_endpoint(
    payload: BacktrackingRequest,
    db: DbSession,
    service: OptimizationServiceDep,
) -> BacktrackingResponse:
    try:
        return service.run_backtracking(db=db, request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/las-vegas",
    response_model=LasVegasResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Optimizar cartera mediante algoritmo probabilístico Las Vegas",
)
def run_las_vegas_endpoint(
    payload: LasVegasRequest,
    db: DbSession,
    service: OptimizationServiceDep,
) -> LasVegasResponse:
    try:
        return service.run_las_vegas(db=db, request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/compare",
    response_model=CompareOptimizationResponse,
    status_code=status.HTTP_200_OK,
    summary="Comparar Backtracking vs Las Vegas sobre la misma cartera",
)
def compare_optimization_endpoint(
    payload: CompareOptimizationRequest,
    db: DbSession,
    service: OptimizationServiceDep,
) -> CompareOptimizationResponse:
    try:
        return service.compare(db=db, request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
