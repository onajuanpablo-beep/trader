"""
Lightweight intraday quote helper. Used by the alert pipeline when stock_prices
is stale (every-30-min market-hours check). Batches all tickers into a single
yf.download call and falls back to per-ticker fast_info for any ticker the
batch couldn't resolve.
"""
import logging

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


def get_live_prices(tickers: list[str]) -> dict[str, float]:
    """Return {ticker: most_recent_price} for each ticker we could resolve.
    Tickers that fail are silently omitted; the caller decides how to handle
    a missing entry.
    """
    if not tickers:
        return {}
    out: dict[str, float] = {}

    try:
        df = yf.download(
            tickers,
            period="1d",
            interval="1m",
            auto_adjust=True,
            progress=False,
            group_by="ticker",
            threads=True,
        )
    except Exception as e:
        logger.warning("batch download failed: %s: %s", type(e).__name__, e)
        df = None

    if df is not None and not df.empty:
        if isinstance(df.columns, pd.MultiIndex):
            for ticker in tickers:
                try:
                    closes = df[ticker]["Close"].dropna()
                except KeyError:
                    continue
                if not closes.empty:
                    out[ticker] = float(closes.iloc[-1])
        elif len(tickers) == 1:
            # Single-ticker call returns a flat DataFrame. Only safe to
            # attribute to tickers[0] when there's exactly one input — for
            # multi-ticker calls a flat DataFrame is ambiguous, so fall
            # through to the per-ticker fast_info loop below.
            closes = df.get("Close")
            if closes is not None:
                closes = closes.dropna()
                if not closes.empty:
                    out[tickers[0]] = float(closes.iloc[-1])

    # Fall back to fast_info for tickers the batch didn't cover.
    for ticker in tickers:
        if ticker in out:
            continue
        try:
            fi = yf.Ticker(ticker).fast_info
            price = fi.get("last_price") or fi.get("lastPrice") or fi.get("regularMarketPrice")
            if price:
                out[ticker] = float(price)
        except Exception as e:
            logger.warning("%s fast_info fallback failed: %s: %s", ticker, type(e).__name__, e)
    return out
