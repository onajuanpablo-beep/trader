import pandas as pd
from sqlalchemy import text


def get_latest_prices(engine, tickers):
    query = text("""
        SELECT DISTINCT ON (ticker) ticker, close, time
        FROM stock_prices
        WHERE ticker = ANY(:tickers)
        ORDER BY ticker, time DESC
    """)
    with engine.connect() as conn:
        return pd.read_sql(query, conn, params={"tickers": tickers})


def get_price_history(engine, tickers, days=90):
    query = text("""
        SELECT time, ticker, close
        FROM stock_prices
        WHERE ticker = ANY(:tickers)
          AND time >= NOW() - INTERVAL '1 day' * :days
        ORDER BY ticker, time
    """)
    with engine.connect() as conn:
        return pd.read_sql(query, conn, params={"tickers": tickers, "days": days})


def compute_holdings(prices_df, portfolio_shares):
    rows = []
    for _, row in prices_df.iterrows():
        ticker = row["ticker"]
        shares = portfolio_shares.get(ticker, 0)
        if shares > 0:
            rows.append({
                "ticker": ticker,
                "shares": shares,
                "price": row["close"],
                "value": shares * row["close"],
            })
    return pd.DataFrame(rows, columns=["ticker", "shares", "price", "value"])


def compute_30d_returns(engine, tickers):
    query = text("""
        WITH latest AS (
            SELECT DISTINCT ON (ticker) ticker, close AS close_now
            FROM stock_prices
            WHERE ticker = ANY(:tickers)
            ORDER BY ticker, time DESC
        ),
        ago30 AS (
            SELECT DISTINCT ON (ticker) ticker, close AS close_30d
            FROM stock_prices
            WHERE ticker = ANY(:tickers)
              AND time <= NOW() - INTERVAL '30 days'
            ORDER BY ticker, time DESC
        )
        SELECT l.ticker,
               l.close_now,
               a.close_30d,
               (l.close_now - a.close_30d) / a.close_30d * 100 AS return_pct
        FROM latest l
        JOIN ago30 a USING (ticker)
    """)
    with engine.connect() as conn:
        return pd.read_sql(query, conn, params={"tickers": tickers})


def compute_equity_curve(engine, portfolio_shares, days=730):
    tickers = [t for t, s in portfolio_shares.items() if s > 0]
    if not tickers:
        return pd.DataFrame(columns=["time", "portfolio_value"])

    query = text("""
        SELECT time, ticker, close
        FROM stock_prices
        WHERE ticker = ANY(:tickers)
          AND time >= NOW() - INTERVAL '1 day' * :days
        ORDER BY time
    """)
    with engine.connect() as conn:
        df = pd.read_sql(query, conn, params={"tickers": tickers, "days": days})

    if df.empty:
        return pd.DataFrame(columns=["time", "portfolio_value"])

    pivot = df.pivot(index="time", columns="ticker", values="close").ffill()
    shares_s = pd.Series(portfolio_shares)
    pivot["portfolio_value"] = pivot.multiply(shares_s).sum(axis=1)
    return pivot[["portfolio_value"]].reset_index()
