"""
One-shot price refresh for cron. Pulls latest yfinance bars for every TICKER
and upserts into stock_prices. Logs per-ticker row counts and exits non-zero
if any ticker errored, so failures surface in `docker compose logs cron`.
"""
import sys
from datetime import datetime, timezone

from src.config import TICKERS
from src.data_fetcher import update_stock_data
from src.database import get_engine, init_table


def main() -> int:
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[{started}] refresh_prices: starting for {len(TICKERS)} tickers", flush=True)

    engine = get_engine()
    init_table(engine)
    results = update_stock_data(engine, TICKERS)

    errors = {t: r for t, r in results.items() if isinstance(r, str)}
    for t in sorted(results):
        print(f"  {t:<6} {results[t]}", flush=True)

    finished = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[{finished}] refresh_prices: done ({len(errors)} errors)", flush=True)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
