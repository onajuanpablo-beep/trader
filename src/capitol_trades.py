"""
Capitol Trades scraper.

The bff.capitoltrades.com API is firewalled against plain HTTP — we let a
real Chromium do the WAF/auth handshake and capture the JSON the SPA fetches.
For each ticker we open the trades page, listen for bff responses, normalize
into rows, and upsert into congressional_trades.
"""
import re
from datetime import datetime
from typing import Any
from urllib.parse import quote

from playwright.sync_api import (
    TimeoutError as PlaywrightTimeout,
    sync_playwright,
)
from sqlalchemy import text

CAPITOL_TRADES_URL = (
    "https://www.capitoltrades.com/trades"
    "?txTicker={ticker}&pageSize=100&sortBy=-pubDate"
)
BFF_RESPONSE_PATTERN = re.compile(r"bff\.capitoltrades\.com/.*trades", re.I)
PAGE_TIMEOUT_MS = 30_000

_K = 1_000
_M = 1_000_000


def _parse_amount(label: str | None) -> tuple[int | None, int | None]:
    """Parse a CapitolTrades amount label like '1K–15K' into (min, max)."""
    if not label:
        return None, None
    s = label.replace(" ", "").replace(",", "").upper().replace("–", "-")
    nums: list[int] = []
    for tok in re.split(r"[-/]", s):
        m = re.match(r"^\$?(\d+(?:\.\d+)?)([KM]?)\+?$", tok)
        if not m:
            continue
        n = float(m.group(1))
        if m.group(2) == "K":
            n *= _K
        elif m.group(2) == "M":
            n *= _M
        nums.append(int(n))
    if not nums:
        return None, None
    if len(nums) == 1:
        return nums[0], None
    return min(nums), max(nums)


def _parse_date(value: Any) -> str | None:
    if not value:
        return None
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%fZ", "%m/%d/%Y"):
            try:
                return datetime.strptime(value[: len(fmt) + 4], fmt).date().isoformat()
            except ValueError:
                continue
        return value[:10] if len(value) >= 10 else None
    return None


def _get_nested(d: dict, *paths) -> Any:
    """Try each dotted path, return first non-empty value."""
    for path in paths:
        cur: Any = d
        for key in path.split("."):
            if not isinstance(cur, dict):
                cur = None
                break
            cur = cur.get(key)
        if cur:
            return cur
    return None


def _normalize_record(raw: dict[str, Any], expected_ticker: str) -> dict[str, Any] | None:
    politician = _get_nested(raw, "politician.fullName", "politician.name", "politicianName", "name")
    if not politician:
        return None
    raw_ticker = _get_nested(raw, "asset.assetTicker", "asset.ticker", "assetTicker", "ticker")
    if not raw_ticker:
        return None
    if raw_ticker.upper() != expected_ticker.upper():
        return None
    amount_label = _get_nested(raw, "value", "amount", "txValue")
    amount_min, amount_max = _parse_amount(amount_label if isinstance(amount_label, str) else None)
    return {
        "politician": politician,
        "chamber": _get_nested(raw, "politician.chamber", "chamber"),
        "party": _get_nested(raw, "politician.party", "party"),
        "state": _get_nested(raw, "politician.state", "state"),
        "ticker": raw_ticker.upper(),
        "asset_name": _get_nested(raw, "asset.assetName", "asset.name", "assetName"),
        "transaction_type": _get_nested(raw, "txType", "transactionType", "type"),
        "traded_date": _parse_date(_get_nested(raw, "txDate", "transactionDate", "tradedDate")),
        "published_date": _parse_date(_get_nested(raw, "pubDate", "publishedDate", "disclosureDate")),
        "amount_min": amount_min,
        "amount_max": amount_max,
        "amount_label": amount_label if isinstance(amount_label, str) else None,
        "source_url": f"https://www.capitoltrades.com/trades?txTicker={raw_ticker}",
    }


def fetch_trades_for_ticker(ticker: str, browser, debug: bool = False) -> list[dict]:
    context = browser.new_context(
        user_agent=(
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1280, "height": 900},
    )
    page = context.new_page()
    captured: list[Any] = []

    def on_response(response):
        if BFF_RESPONSE_PATTERN.search(response.url):
            try:
                captured.append(response.json())
            except Exception:
                pass

    page.on("response", on_response)
    url = CAPITOL_TRADES_URL.format(ticker=quote(ticker))
    try:
        page.goto(url, timeout=PAGE_TIMEOUT_MS, wait_until="networkidle")
    except PlaywrightTimeout:
        pass
    finally:
        context.close()

    if debug:
        print(f"[capitol_trades] {ticker}: captured {len(captured)} bff payloads", flush=True)
        for i, p in enumerate(captured[:2]):
            keys = list(p.keys()) if isinstance(p, dict) else type(p).__name__
            print(f"  payload[{i}] top-level: {keys}", flush=True)

    rows: list[dict] = []
    for payload in captured:
        items = None
        if isinstance(payload, dict):
            items = payload.get("data") or payload.get("items") or payload.get("trades")
        if not isinstance(items, list):
            continue
        for raw in items:
            if not isinstance(raw, dict):
                continue
            rec = _normalize_record(raw, ticker)
            if rec:
                rows.append(rec)
    return rows


def _upsert_rows(engine, rows: list[dict]) -> int:
    if not rows:
        return 0
    sql = text("""
        INSERT INTO congressional_trades
            (politician, chamber, party, state, ticker, asset_name,
             transaction_type, traded_date, published_date,
             amount_min, amount_max, amount_label, source_url)
        VALUES
            (:politician, :chamber, :party, :state, :ticker, :asset_name,
             :transaction_type, :traded_date, :published_date,
             :amount_min, :amount_max, :amount_label, :source_url)
        ON CONFLICT ON CONSTRAINT congressional_trades_dedup
            DO UPDATE SET
                published_date = EXCLUDED.published_date,
                amount_min = EXCLUDED.amount_min,
                amount_max = EXCLUDED.amount_max,
                source_url = EXCLUDED.source_url,
                fetched_at = now()
    """)
    with engine.begin() as conn:
        for row in rows:
            conn.execute(sql, row)
    return len(rows)


def refresh_capitol_trades(engine, tickers: list[str], debug: bool = False) -> dict[str, int | str]:
    """Scrape each ticker, upsert into congressional_trades.
    Returns {ticker: row_count} or {ticker: "ERROR: ..."} per ticker.
    """
    results: dict[str, int | str] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for ticker in tickers:
                try:
                    rows = fetch_trades_for_ticker(ticker, browser, debug=debug)
                    results[ticker] = _upsert_rows(engine, rows)
                except Exception as e:
                    results[ticker] = f"ERROR: {type(e).__name__}: {e}"
        finally:
            browser.close()
    return results
