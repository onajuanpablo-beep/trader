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
        has_timescale = conn.execute(text(
            "SELECT 1 FROM pg_extension WHERE extname = 'timescaledb'"
        )).scalar() is not None
        if has_timescale:
            conn.execute(text(
                "SELECT create_hypertable('stock_prices', 'time', if_not_exists => TRUE)"
            ))
