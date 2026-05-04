import pandas as pd
import yfinance as yf
from sqlalchemy import text


def update_stock_data(engine, tickers, period="2y"):
    results = {}
    for ticker in tickers:
        try:
            df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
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
            df["time"] = pd.to_datetime(df["time"]).dt.tz_localize("UTC")

            rows = df.to_dict("records")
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
            results[ticker] = len(rows)
        except Exception as e:
            results[ticker] = f"ERROR: {e}"

    return results
