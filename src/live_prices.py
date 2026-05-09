"""
Lightweight intraday quote helper. Used by the alert pipeline when stock_prices
is stale (every-30-min market-hours check). Uses yfinance fast_info; falls back
to a tiny 1-day/1-minute history fetch if fast_info doesn't carry a price.
"""
import yfinance as yf


def get_live_prices(tickers: list[str]) -> dict[str, float]:
    """Return {ticker: most_recent_price} for each ticker we could resolve.
    Tickers that fail are silently omitted; the caller decides how to handle
    a missing entry.
    """
    out: dict[str, float] = {}
    for ticker in tickers:
        try:
            tk = yf.Ticker(ticker)
            price = None
            try:
                fi = tk.fast_info
                price = fi.get("last_price") or fi.get("lastPrice") or fi.get("regularMarketPrice")
            except Exception:
                price = None
            if not price:
                hist = tk.history(period="1d", interval="1m")
                if not hist.empty:
                    price = float(hist["Close"].iloc[-1])
            if price:
                out[ticker] = float(price)
        except Exception as e:
            print(f"[live_prices] {ticker}: {type(e).__name__}: {e}", flush=True)
    return out
