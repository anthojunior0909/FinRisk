from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.asset import (
    AssetCreate,
    AssetHistoryResponse,
    AssetResponse,
    HistoryPeriod,
    PopularAssetResponse,
)
from app.services.asset_service import AssetService
from app.services.market_data import (
    MarketDataUpstreamError,
    TickerNotFoundError,
    default_market_data_provider,
)

router = APIRouter(prefix="/assets", tags=["assets"])


def get_asset_service() -> AssetService:
    return AssetService(provider=default_market_data_provider)


DbSession = Annotated[Session, Depends(get_db)]
AssetServiceDep = Annotated[AssetService, Depends(get_asset_service)]


@router.get("", response_model=list[AssetResponse], summary="Listar activos guardados en caché")
def list_assets(db: DbSession, service: AssetServiceDep) -> list[AssetResponse]:
    return service.list_assets(db)


@router.get(
    "/popular",
    response_model=list[PopularAssetResponse],
    summary="Activos populares sugeridos para agregar",
)
def list_popular_assets(service: AssetServiceDep) -> list[PopularAssetResponse]:
    return service.get_popular_assets()


@router.post(
    "",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar un activo y sincronizar su historial inicial",
)
def add_asset(
    payload: AssetCreate,
    response: Response,
    db: DbSession,
    service: AssetServiceDep,
) -> AssetResponse:
    try:
        asset, created = service.create_or_get_asset(
            db, ticker=payload.ticker, initial_period=payload.period
        )
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    if not created:
        response.status_code = status.HTTP_200_OK
    return asset


@router.get(
    "/{ticker}/prices",
    response_model=AssetHistoryResponse,
    summary="Obtener precios históricos con caché local en MySQL",
)
def get_asset_prices(
    ticker: str,
    db: DbSession,
    service: AssetServiceDep,
    period: Annotated[HistoryPeriod, Query()] = "1y",
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    force_refresh: Annotated[bool, Query()] = False,
) -> AssetHistoryResponse:
    try:
        return service.get_asset_history(
            db=db,
            ticker=ticker,
            period=period,
            start_date=start_date,
            end_date=end_date,
            force_refresh=force_refresh,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except TickerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.delete(
    "/{ticker}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un activo y su caché histórica",
)
def delete_asset(ticker: str, db: DbSession, service: AssetServiceDep) -> Response:
    deleted = service.delete_asset(db, ticker)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El activo '{ticker.upper()}' no existe en el catálogo local.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
