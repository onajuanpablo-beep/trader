import logging
import time

import pandas as pd
import yfinance as yf
from requests.exceptions import RequestException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

_MAX_RETRIES = 2
_BACKOFF_BASE_SECS = 2.0


_RETRYABLE = (RequestException, ValueError)


def _download_with_retry(ticker: str, period: str) -> pd.DataFrame:
    """Retry yfinance on transient errors so one blip doesn't drop a ticker
    from the daily refresh. yfinance raises ValueError on transient JSON
    parse failures from upstream rate-limiting, so include it. Re-raises
    after _MAX_RETRIES attempts."""
    for attempt in range(_MAX_RETRIES + 1):
        try:
            return yf.download(ticker, period=period, auto_adjust=True, progress=False)
        except _RETRYABLE as e:
            if attempt == _MAX_RETRIES:
                raise
            delay = _BACKOFF_BASE_SECS * (2 ** attempt)
            logger.warning(
                "%s: %s (attempt %d/%d), retrying in %.0fs",
                ticker, e.__class__.__name__, attempt + 1, _MAX_RETRIES + 1, delay,
            )
            time.sleep(delay)
    raise RuntimeError("unreachable")  # loop exits only via return or raise


def update_stock_data(engine, tickers, period="2y"):
    results = {}
    for ticker in tickers:
        try:
            df = _download_with_retry(ticker, period)
        except _RETRYABLE as e:
            results[ticker] = f"ERROR fetch: {e.__class__.__name__}: {e}"
            continue

        if df.empty:
            results[ticker] = 0
            continue

        # Flatten MultiIndex columns returned by yfinance 0.2+ for single tickers
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.rename(columns=str.lower)
        df.index.name = "time"
        df = df.reset_index()[["time", "open", "high", "low", "close", "volume"]]
        df["ticker"] = ticker
        # yfinance returns naive index for daily bars but tz-aware for intraday;
        # localize when naive, convert when already aware. Plain tz_localize raises
        # on aware data, so the conditional matters when period is intraday.
        t = pd.to_datetime(df["time"])
        df["time"] = t.dt.tz_localize("UTC") if t.dt.tz is None else t.dt.tz_convert("UTC")

        rows = df.to_dict("records")
        try:
            with engine.begin() as conn:
                conn.execute(
                    text("""
                        INSERT INTO stock_prices
                            (time, ticker, open, high, low, close, volume)
                        VALUES
                            (:time, :ticker, :open, :high, :low, :close, :volume)
                        ON CONFLICT DO NOTHING
                    """),
                    rows,
                )
        except SQLAlchemyError as e:
            results[ticker] = f"ERROR db: {e.__class__.__name__}"
            continue
        results[ticker] = len(rows)

    return results
