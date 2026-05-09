"""
Rising-edge alert detection for the price/cost ratio.

Compares the most recent close price to the configured cost basis in
PRICE_PAID and remembers whether the ratio was above 1 on the prior check.
Returns alert records only when a ticker transitions from <=1 to >1 since
the last invocation, so the cron can run daily without spamming inboxes.
"""
from dataclasses import dataclass

from sqlalchemy import text


@dataclass
class PriceAlert:
    ticker: str
    price_paid: float
    current_price: float
    ratio: float


def _latest_prices(engine, tickers: list[str]) -> dict[str, float]:
    if not tickers:
        return {}
    sql = text("""
        SELECT DISTINCT ON (ticker) ticker, close
        FROM stock_prices
        WHERE ticker = ANY(:tickers)
        ORDER BY ticker, time DESC
    """)
    with engine.connect() as conn:
        rows = conn.execute(sql, {"tickers": tickers}).all()
    return {r.ticker: float(r.close) for r in rows}


def _load_state(engine) -> dict[str, bool]:
    sql = text("SELECT ticker, last_above_one FROM price_alert_state")
    with engine.connect() as conn:
        return {r.ticker: r.last_above_one for r in conn.execute(sql).all()}


def _save_state(engine, ticker: str, above_one: bool, ratio: float) -> None:
    sql = text("""
        INSERT INTO price_alert_state (ticker, last_above_one, last_ratio, last_check)
        VALUES (:ticker, :above, :ratio, now())
        ON CONFLICT (ticker) DO UPDATE
            SET last_above_one = EXCLUDED.last_above_one,
                last_ratio     = EXCLUDED.last_ratio,
                last_check     = now()
    """)
    with engine.begin() as conn:
        conn.execute(sql, {"ticker": ticker, "above": above_one, "ratio": ratio})


def detect_rising_edges(
    engine,
    price_paid: dict[str, float],
    latest_prices: dict[str, float] | None = None,
) -> list[PriceAlert]:
    """Compare each ticker's latest close to its cost basis and return alerts
    for tickers that just transitioned to ratio > 1 since the last check.
    Always persists the new state regardless of whether an alert fires.

    `latest_prices` overrides the stock_prices DB lookup; pass it when
    you have fresher (e.g., intraday) quotes than the daily bars.
    """
    if not price_paid:
        return []
    tickers = sorted(price_paid)
    latest = latest_prices if latest_prices is not None else _latest_prices(engine, tickers)
    prior = _load_state(engine)
    triggered: list[PriceAlert] = []
    for ticker in tickers:
        current = latest.get(ticker)
        if current is None:
            continue
        paid = price_paid[ticker]
        ratio = current / paid
        above = ratio > 1.0
        if above and not prior.get(ticker, False):
            triggered.append(PriceAlert(
                ticker=ticker, price_paid=paid, current_price=current, ratio=ratio,
            ))
        _save_state(engine, ticker, above, ratio)
    return triggered
