
import logging
import sqlite3

import httpx

from fastapi import APIRouter, HTTPException, Query
from pydantic import ValidationError

from backend.app.agents.analysis_agent import (
    AgentAnalysisReport,
    analyze_market_integrity,
)
from backend.app.agents.historical_analysis import (
    HistoricalAnalysisReport,
    analyze_market_observation_history,
)
from backend.app.agents.integrity import (
    IntegrityReport,
    analyze_token_price_integrity,
)
from backend.app.agents.unified_integrity import (
    UnifiedIntegrityReport,
    analyze_unified_integrity,
)
from backend.app.services.coingecko import get_solana_token_price
from backend.app.services.observations import get_recent_observations
from backend.app.validators.market_observation import MarketObservationRecord
from backend.app.validators.token_price import TokenPriceResponse


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1",
    tags=["market-data"],
)


@router.get(
    "/solana/tokens/{token_address}/price",
    response_model=TokenPriceResponse,
)
def read_solana_token_price(
    token_address: str,
) -> TokenPriceResponse:
    try:
        return get_solana_token_price(token_address)

    except ValidationError as exc:
        raise HTTPException(
            status_code=502,
            detail="CoinGecko returned an invalid token-price response.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"CoinGecko API returned HTTP {exc.response.status_code}.",
        ) from exc

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to CoinGecko API.",
        ) from exc


@router.get(
    "/solana/tokens/{token_address}/integrity",
    response_model=IntegrityReport,
)
def read_solana_token_integrity(
    token_address: str,
) -> IntegrityReport:
    try:
        token_price_response = get_solana_token_price(token_address)

        return analyze_token_price_integrity(
            token_address,
            token_price_response,
        )

    except ValidationError as exc:
        raise HTTPException(
            status_code=502,
            detail="CoinGecko returned an invalid token-price response.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"CoinGecko API returned HTTP {exc.response.status_code}.",
        ) from exc

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to CoinGecko API.",
        ) from exc


@router.get(
    "/solana/tokens/{token_address}/unified-integrity",
    response_model=UnifiedIntegrityReport,
)
def read_solana_token_unified_integrity(
    token_address: str,
) -> UnifiedIntegrityReport:
    try:
        return analyze_unified_integrity(token_address)

    except ValidationError as exc:
        raise HTTPException(
            status_code=502,
            detail="An external data source returned invalid data.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"An external API returned HTTP {exc.response.status_code}.",
        ) from exc

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to an external data source.",
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail="An external data source returned an invalid response.",
        ) from exc


@router.get(
    "/solana/tokens/{token_address}/historical-analysis",
    response_model=HistoricalAnalysisReport,
)
def read_solana_token_historical_analysis(
    token_address: str,
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
    ),
    expected_interval_seconds: int = Query(
        default=120,
        ge=1,
    ),
) -> HistoricalAnalysisReport:
    try:
        return analyze_market_observation_history(
            token_address=token_address,
            limit=limit,
            expected_interval_seconds=expected_interval_seconds,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve historical market observations.",
        ) from exc


@router.get(
    "/solana/tokens/{token_address}/observations",
    response_model=list[MarketObservationRecord],
)
def read_solana_token_observations(
    token_address: str,
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
    ),
) -> list[MarketObservationRecord]:
    try:
        records = get_recent_observations(
            token_address=token_address,
            limit=limit,
        )

        return [
            MarketObservationRecord.model_validate(record)
            for record in reversed(records)
        ]

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve historical market observations.",
        ) from exc

    except ValidationError as exc:
        raise HTTPException(
            status_code=500,
            detail="Stored market observations contain invalid records.",
        ) from exc


@router.get(
    "/solana/tokens/{token_address}/ai-analysis",
    response_model=AgentAnalysisReport,
)
def read_solana_token_ai_analysis(
    token_address: str,
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
    ),
    expected_interval_seconds: int = Query(
        default=120,
        ge=1,
    ),
) -> AgentAnalysisReport:
    try:
        unified_report = analyze_unified_integrity(token_address)

    except ValidationError as exc:
        raise HTTPException(
            status_code=502,
            detail="An external data source returned invalid data.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"An external API returned HTTP {exc.response.status_code}.",
        ) from exc

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to an external data source.",
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail="An external data source returned an invalid response.",
        ) from exc

    try:
        historical_report = analyze_market_observation_history(
            token_address=token_address,
            limit=limit,
            expected_interval_seconds=expected_interval_seconds,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve historical market observations.",
        ) from exc

    try:
        return analyze_market_integrity(
            unified_report=unified_report,
            historical_report=historical_report,
        )

    except (RuntimeError, ValueError) as exc:
        logger.error(
            "AI analysis failed (%s): %s",
            type(exc).__name__,
            str(exc),
        )
        raise HTTPException(
            status_code=502,
            detail="AI Analyst could not produce a valid evidence-grounded report.",
        ) from exc
