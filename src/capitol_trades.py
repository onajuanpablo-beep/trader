"""
Capitol Trades scraper.

The bff.capitoltrades.com API is firewalled (CloudFront WAF returns 503 to
direct requests, even from the browser's request context). Trade data is
rendered into the DOM as React Server Components, so we drive Chromium via
Playwright, paginate through the global recent-trades feed, parse the
rendered table, and filter to our target tickers in Python.
"""
import re
from datetime import date, datetime, timedelta
from typing import Any

from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeout,
    sync_playwright,
)
from sqlalchemy import text

PAGE_URL = "https://www.capitoltrades.com/trades?pageSize=100&page={page}"
PAGE_TIMEOUT_MS = 30_000
DEFAULT_CUTOFF_DAYS = 30
MAX_PAGES = 60  # hard cap so a parse failure can't run forever
MAX_CONSECUTIVE_TIMEOUTS = 3  # bail out if the site is down
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

_K = 1_000
_M = 1_000_000

_MONTHS = {m: i + 1 for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
)}


def _parse_amount(label: str | None) -> tuple[int | None, int | None]:
    """Parse a CapitolTrades amount label like '1K–15K' into (min, max)."""
    if not label:
        return None, None
    s = label.replace(" ", "").replace(",", "").upper().replace("–", "-").replace("—", "-")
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


def _parse_relative_date(text: str, today: date) -> date | None:
    """Capitol Trades date cells look like 'Today', 'Yesterday', '13:02\\nYesterday',
    or '1 May\\n2026'. Returns the date or None if unparseable.
    """
    if not text:
        return None
    cleaned = text.replace("\n", " ").strip()
    low = cleaned.lower()
    if "today" in low:
        return today
    if "yesterday" in low:
        return today - timedelta(days=1)
    # 'DD MonthName YYYY' (with optional time prefix like '13:02 1 May 2026')
    m = re.search(r"(\d{1,2})\s+([A-Z][a-z]{2})\s+(\d{4})", cleaned)
    if m:
        day, mon, year = int(m.group(1)), _MONTHS.get(m.group(2)), int(m.group(3))
        if mon:
            try:
                return date(year, mon, day)
            except ValueError:
                return None
    return None


def _safe_text(loc) -> str | None:
    if loc.count() == 0:
        return None
    try:
        return loc.first.inner_text().strip()
    except Exception:
        return None


def _parse_row(row, today: date) -> dict[str, Any] | None:
    cells = row.locator("td")
    politician = _safe_text(row.locator(".politician-name a"))
    if not politician:
        return None
    ticker_full = _safe_text(row.locator(".issuer-ticker")) or ""
    ticker = ticker_full.split(":")[0].strip().upper()
    if not ticker or ticker == "N/A":
        return None
    pub_text = cells.nth(2).inner_text() if cells.count() > 2 else ""
    traded_text = cells.nth(3).inner_text() if cells.count() > 3 else ""
    transaction_type = (cells.nth(6).inner_text().strip() if cells.count() > 6 else "").title() or None
    amount_label = (cells.nth(7).inner_text().strip() if cells.count() > 7 else "") or None
    amount_min, amount_max = _parse_amount(amount_label)
    detail_link = row.locator("a[href^='/trades/']").first
    detail_href = detail_link.get_attribute("href") if detail_link.count() else None
    source_url = (
        f"https://www.capitoltrades.com{detail_href}" if detail_href
        else f"https://www.capitoltrades.com/trades"
    )
    return {
        "politician": politician,
        "chamber": _safe_text(row.locator(".chamber")),
        "party": _safe_text(row.locator(".party")),
        "state": _safe_text(row.locator(".us-state-compact")),
        "ticker": ticker,
        "asset_name": _safe_text(row.locator(".issuer-name a")),
        "transaction_type": transaction_type,
        "traded_date": _parse_relative_date(traded_text, today),
        "published_date": _parse_relative_date(pub_text, today),
        "amount_min": amount_min,
        "amount_max": amount_max,
        "amount_label": amount_label,
        "source_url": source_url,
    }


def _scrape_pages(
    page: Page,
    target_tickers: set[str],
    cutoff: date,
    max_pages: int,
    debug: bool,
) -> list[dict]:
    today = date.today()
    rows_for_targets: list[dict] = []
    consecutive_timeouts = 0
    for page_num in range(1, max_pages + 1):
        try:
            page.goto(PAGE_URL.format(page=page_num), timeout=PAGE_TIMEOUT_MS, wait_until="networkidle")
            consecutive_timeouts = 0
        except PlaywrightTimeout:
            consecutive_timeouts += 1
            if debug:
                print(
                    f"[capitol_trades] page {page_num}: navigation timeout "
                    f"({consecutive_timeouts}/{MAX_CONSECUTIVE_TIMEOUTS})",
                    flush=True,
                )
            if consecutive_timeouts >= MAX_CONSECUTIVE_TIMEOUTS:
                if debug:
                    print("[capitol_trades] too many consecutive timeouts, stopping", flush=True)
                break
            continue
        page.wait_for_timeout(800)
        rows = page.locator("table tbody tr")
        n = rows.count()
        if n == 0:
            if debug:
                print(f"[capitol_trades] page {page_num}: 0 rows, stopping", flush=True)
            break
        oldest_dt: date | None = None
        page_hits = 0
        for i in range(n):
            row = rows.nth(i)
            try:
                rec = _parse_row(row, today)
            except Exception:
                continue
            if not rec:
                continue
            # Fall back to traded_date so rows with an unparseable published_date
            # still feed the cutoff heuristic and let us stop pagination early.
            row_dt = rec["published_date"] or rec["traded_date"]
            if row_dt and (oldest_dt is None or row_dt < oldest_dt):
                oldest_dt = row_dt
            if rec["ticker"] in target_tickers:
                rows_for_targets.append(rec)
                page_hits += 1
        if debug:
            print(
                f"[capitol_trades] page {page_num}: {n} rows, oldest_dt={oldest_dt}, "
                f"target_hits={page_hits}",
                flush=True,
            )
        if oldest_dt and oldest_dt < cutoff:
            break
    return rows_for_targets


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


def refresh_capitol_trades(
    engine,
    tickers: list[str],
    cutoff_days: int = DEFAULT_CUTOFF_DAYS,
    max_pages: int = MAX_PAGES,
    debug: bool = False,
) -> dict[str, int | str]:
    """Scrape recent global feed, filter to `tickers`, upsert per-ticker counts.
    Returns {ticker: row_count}; on a top-level failure, every ticker maps to
    "ERROR: ...".
    """
    target_tickers = {t.upper() for t in tickers}
    cutoff = date.today() - timedelta(days=cutoff_days)
    by_ticker: dict[str, list[dict]] = {t: [] for t in target_tickers}
    error: str | None = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                ctx = browser.new_context(user_agent=USER_AGENT, viewport={"width": 1280, "height": 900})
                page = ctx.new_page()
                rows = _scrape_pages(page, target_tickers, cutoff, max_pages, debug)
                for rec in rows:
                    by_ticker.setdefault(rec["ticker"], []).append(rec)
                ctx.close()
            finally:
                browser.close()
    except Exception as e:
        error = f"ERROR: {type(e).__name__}: {e}"

    results: dict[str, int | str] = {}
    for ticker in target_tickers:
        if error:
            results[ticker] = error
            continue
        try:
            results[ticker] = _upsert_rows(engine, by_ticker.get(ticker, []))
        except Exception as e:
            results[ticker] = f"ERROR: {type(e).__name__}: {e}"
    return results
