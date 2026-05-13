from functools import lru_cache

from sqlalchemy import create_engine, text
from src.config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD


@lru_cache(maxsize=1)
def get_engine():
    url = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(url)


def init_table(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS stock_prices (
                time    TIMESTAMPTZ      NOT NULL,
                ticker  TEXT             NOT NULL,
                open    DOUBLE PRECISION,
                high    DOUBLE PRECISION,
                low     DOUBLE PRECISION,
                close   DOUBLE PRECISION,
                volume  BIGINT,
                PRIMARY KEY (time, ticker)
            )
        """))
        # Matches the common query shape: WHERE ticker = ANY(...) ORDER BY ticker, time DESC.
        # Hypertables add their own time-partitioned indexes; this helps the
        # plain-Postgres fallback path and per-ticker DISTINCT ON scans.
        conn.execute(text(
            "CREATE INDEX IF NOT EXISTS stock_prices_ticker_time_idx "
            "ON stock_prices (ticker, time DESC)"
        ))
        has_timescale = conn.execute(text(
            "SELECT 1 FROM pg_extension WHERE extname = 'timescaledb'"
        )).scalar() is not None
        if has_timescale:
            conn.execute(text(
                "SELECT create_hypertable('stock_prices', 'time', if_not_exists => TRUE)"
            ))


def init_price_alert_state_table(engine):
    """Tracks per-ticker rising-edge dedup state for the price/cost alert."""
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS price_alert_state (
                ticker          TEXT PRIMARY KEY,
                last_above_one  BOOLEAN NOT NULL,
                last_ratio      DOUBLE PRECISION,
                last_check      TIMESTAMPTZ DEFAULT now()
            )
        """))


def init_congressional_trades_table(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS congressional_trades (
                id                BIGSERIAL PRIMARY KEY,
                politician        TEXT        NOT NULL,
                chamber           TEXT,
                party             TEXT,
                state             TEXT,
                ticker            TEXT        NOT NULL,
                asset_name        TEXT,
                transaction_type  TEXT,
                traded_date       DATE,
                published_date    DATE,
                amount_min        BIGINT,
                amount_max        BIGINT,
                amount_label      TEXT,
                source_url        TEXT,
                fetched_at        TIMESTAMPTZ DEFAULT now(),
                CONSTRAINT congressional_trades_dedup
                    UNIQUE NULLS NOT DISTINCT
                    (politician, ticker, traded_date, transaction_type, amount_label)
            )
        """))
        conn.execute(text(
            "CREATE INDEX IF NOT EXISTS congressional_trades_ticker_pubdate_idx "
            "ON congressional_trades (ticker, published_date DESC)"
        ))
