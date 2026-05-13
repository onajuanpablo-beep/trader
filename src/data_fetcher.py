import pandas as pd
import yfinance as yf
from requests.exceptions import RequestException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError


def update_stock_data(engine, tickers, period="2y"):
    results = {}
    for ticker in tickers:
        try:
            df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
        except RequestException as e:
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
