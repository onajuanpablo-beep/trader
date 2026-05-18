"""
One-shot price refresh for cron. Pulls latest yfinance bars for every TICKER
and upserts into stock_prices. Logs per-ticker row counts and exits non-zero
if any ticker errored, so failures surface in `docker compose logs cron`.
"""
import logging
import sys
from datetime import datetime, timezone

from src import setup_logging
from src.config import TICKERS
from src.data_fetcher import update_stock_data
from src.database import get_engine, init_table

logger = logging.getLogger("refresh_prices")


def main() -> int:
    setup_logging()
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    logger.info("[%s] starting for %d tickers", started, len(TICKERS))

    engine = get_engine()
    init_table(engine)
    results = update_stock_data(engine, TICKERS)

    errors = {t: r for t, r in results.items() if isinstance(r, str)}
    for t in sorted(results):
        logger.info("  %-6s %s", t, results[t])

    finished = datetime.now(timezone.utc).isoformat(timespec="seconds")
    logger.info("[%s] done (%d errors)", finished, len(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
