from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.schemas.simulation import (
    BacktestRequest,
    BacktestResponse,
    CompareModelsRequest,
    CompareModelsResponse,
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


SimulationServiceDep = Annotated[SimulationService, Depends(get_simulation_service)]


@router.post(
    "/monte-carlo",
    response_model=MonteCarloResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ejecutar simulación Monte Carlo (GBM, t-Student, Markov o GARCH)",
)
def run_monte_carlo_endpoint(
    payload: MonteCarloRequest,
    service: SimulationServiceDep,
) -> MonteCarloResponse:
    try:
        return service.run_monte_carlo(request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/compare-models",
    response_model=CompareModelsResponse,
    status_code=status.HTTP_200_OK,
    summary="Comparar GBM, t-Student, Markov y GARCH(1,1) sobre la misma cartera",
)
def compare_models_endpoint(
    payload: CompareModelsRequest,
    service: SimulationServiceDep,
) -> CompareModelsResponse:
    try:
        return service.compare_models(request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post(
    "/backtest-var",
    response_model=BacktestResponse,
    status_code=status.HTTP_200_OK,
    summary="Ejecutar backtesting out-of-sample de VaR con Prueba de Kupiec",
)
def backtest_var_endpoint(
    payload: BacktestRequest,
    service: SimulationServiceDep,
) -> BacktestResponse:
    try:
        return service.run_backtest_var(request=payload)
    except (ValueError, InsufficientHistoricalDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get(
    "",
    response_model=list[SimulationRunSummary],
    summary="Listar simulaciones guardadas",
)
def list_simulations_endpoint(
    service: SimulationServiceDep,
    algorithm_type: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> list[SimulationRunSummary]:
    return service.list_simulations(algorithm_type=algorithm_type, limit=limit)


@router.get(
    "/{simulation_id}",
    response_model=MonteCarloResponse,
    summary="Obtener detalle completo de una simulación guardada",
)
def get_simulation_endpoint(
    simulation_id: int,
    service: SimulationServiceDep,
) -> MonteCarloResponse:
    sim = service.get_simulation(simulation_id=simulation_id)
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
    service: SimulationServiceDep,
) -> Response:
    deleted = service.delete_simulation(simulation_id=simulation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulación #{simulation_id} no encontrada.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
