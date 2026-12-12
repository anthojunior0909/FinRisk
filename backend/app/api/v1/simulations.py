from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.simulation import (
    MonteCarloRequest,
    MonteCarloResponse,
    SimulationRunSummary,
)
from app.services.market_data import (
    MarketDataUpstreamError,
    TickerNotFoundError,
    default_market_data_provider,
)
from app.services.simulation_service import (
    InsufficientHistoricalDataError,
    SimulationService,
)

router = APIRouter(prefix="/simulations", tags=["simulations"])


def get_simulation_service() -> SimulationService:
    return SimulationService(provider=default_market_data_provider)


DbSession = Annotated[Session, Depends(get_db)]
SimulationServiceDep = Annotated[SimulationService, Depends(get_simulation_service)]


@router.post(
    "/monte-carlo",
    response_model=MonteCarloResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ejecutar simulación Monte Carlo de cartera y persistir resultados",
)
def run_monte_carlo_endpoint(
    payload: MonteCarloRequest,
    db: DbSession,
    service: SimulationServiceDep,
) -> MonteCarloResponse:
    try:
        return service.run_monte_carlo(db=db, request=payload)
    except InsufficientHistoricalDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc


@router.get(
    "",
    response_model=list[SimulationRunSummary],
    summary="Listar simulaciones guardadas en MySQL",
)
def list_simulations_endpoint(
    db: DbSession,
    service: SimulationServiceDep,
    algorithm_type: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> list[SimulationRunSummary]:
    return service.list_simulations(db=db, algorithm_type=algorithm_type, limit=limit)


@router.get(
    "/{simulation_id}",
    response_model=MonteCarloResponse,
    summary="Obtener detalle completo de una simulación guardada",
)
def get_simulation_endpoint(
    simulation_id: int,
    db: DbSession,
    service: SimulationServiceDep,
) -> MonteCarloResponse:
    sim = service.get_simulation(db=db, simulation_id=simulation_id)
    if sim is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulación #{simulation_id} no encontrada.",
        )
    return sim


@router.delete(
    "/{simulation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una simulación del historial",
)
def delete_simulation_endpoint(
    simulation_id: int,
    db: DbSession,
    service: SimulationServiceDep,
) -> Response:
    deleted = service.delete_simulation(db=db, simulation_id=simulation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulación #{simulation_id} no encontrada.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
