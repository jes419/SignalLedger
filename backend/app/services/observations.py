
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "market_observations.db"


def _resolve_db_path(
    db_path: str | Path | None = None,
) -> Path:
    if db_path is None:
        return DEFAULT_DB_PATH

    return Path(db_path)


def _normalize_timestamp(
    value: datetime | None,
    field_name: str,
    use_current_time: bool = False,
) -> str | None:
    if value is None:
        if not use_current_time:
            return None

        value = datetime.now(timezone.utc)

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(
            f"{field_name} must include timezone information."
        )

    return value.astimezone(timezone.utc).isoformat()


def _to_decimal(
    value: Decimal | str | int | float,
    field_name: str,
    allow_zero: bool = False,
) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be a valid number.")

    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid number.")

    if not result.is_finite():
        raise ValueError(f"{field_name} must be finite.")

    if allow_zero:
        if result < 0:
            raise ValueError(f"{field_name} cannot be negative.")
    elif result <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")

    return result


def _connect(
    db_path: str | Path | None = None,
) -> sqlite3.Connection:
    path = _resolve_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(path),
        timeout=10.0,
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS market_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_address TEXT NOT NULL,
            source TEXT NOT NULL,
            price_usd TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            source_timestamp TEXT,
            dex_id TEXT,
            pair_address TEXT,
            liquidity_usd TEXT,
            quote_symbol TEXT
        );

        CREATE INDEX IF NOT EXISTS
        idx_observations_token_source_time
        ON market_observations (
            token_address,
            source,
            observed_at
        );

        CREATE INDEX IF NOT EXISTS
        idx_observations_token_time
        ON market_observations (
            token_address,
            observed_at
        );
        """
    )

    connection.commit()

    return connection


def init_observation_store(
    db_path: str | Path | None = None,
) -> str:
    connection = _connect(db_path)
    connection.close()

    return str(_resolve_db_path(db_path))


def record_market_observation(
    token_address: str,
    source: str,
    price_usd: Decimal | str | int | float,
    observed_at: datetime | None = None,
    source_timestamp: datetime | None = None,
    dex_id: str | None = None,
    pair_address: str | None = None,
    liquidity_usd: Decimal | str | int | float | None = None,
    quote_symbol: str | None = None,
    db_path: str | Path | None = None,
) -> int:
    if not isinstance(token_address, str) or not token_address.strip():
        raise ValueError("Token address cannot be empty.")

    if not isinstance(source, str) or not source.strip():
        raise ValueError("Source name cannot be empty.")

    token_address = token_address.strip()
    source = source.strip()

    validated_price = _to_decimal(
        price_usd,
        "Price",
    )

    validated_liquidity = None

    if liquidity_usd is not None:
        validated_liquidity = _to_decimal(
            liquidity_usd,
            "Liquidity",
            allow_zero=True,
        )

    normalized_observed_at = _normalize_timestamp(
        observed_at,
        "Observation timestamp",
        use_current_time=True,
    )

    normalized_source_timestamp = _normalize_timestamp(
        source_timestamp,
        "Source timestamp",
    )

    connection = _connect(db_path)

    try:
        cursor = connection.execute(
            """
            INSERT INTO market_observations (
                token_address,
                source,
                price_usd,
                observed_at,
                source_timestamp,
                dex_id,
                pair_address,
                liquidity_usd,
                quote_symbol
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                token_address,
                source,
                str(validated_price),
                normalized_observed_at,
                normalized_source_timestamp,
                dex_id,
                pair_address,
                (
                    str(validated_liquidity)
                    if validated_liquidity is not None
                    else None
                ),
                quote_symbol,
            ),
        )

        connection.commit()

        return int(cursor.lastrowid)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_recent_observations(
    token_address: str,
    limit: int = 20,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    if not isinstance(token_address, str) or not token_address.strip():
        raise ValueError("Token address cannot be empty.")

    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    connection = _connect(db_path)

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                token_address,
                source,
                price_usd,
                observed_at,
                source_timestamp,
                dex_id,
                pair_address,
                liquidity_usd,
                quote_symbol
            FROM market_observations
            WHERE token_address = ?
            ORDER BY observed_at DESC, id DESC
            LIMIT ?
            """,
            (token_address.strip(), limit),
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()
