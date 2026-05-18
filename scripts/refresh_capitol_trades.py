"""
One-shot Capitol Trades refresh for cron. Scrapes recent congressional
trades for every ticker in DEFAULT_PORTFOLIO_SHARES and upserts them into
congressional_trades. Logs per-ticker counts; exits non-zero if any ticker
errored, so failures surface in `docker compose logs cron`.
"""
import logging
import sys
from datetime import datetime, timezone

from src import setup_logging
from src.capitol_trades import refresh_capitol_trades
from src.config import DEFAULT_PORTFOLIO_SHARES
from src.database import get_engine, init_congressional_trades_table

logger = logging.getLogger("refresh_capitol_trades")


def main() -> int:
    setup_logging()
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    tickers = sorted(DEFAULT_PORTFOLIO_SHARES.keys())
    logger.info("[%s] starting for %d tickers", started, len(tickers))

    engine = get_engine()
    init_congressional_trades_table(engine)
    debug = "--debug" in sys.argv
    results = refresh_capitol_trades(engine, tickers, debug=debug)

    errors = {t: r for t, r in results.items() if isinstance(r, str)}
    for t in sorted(results):
        logger.info("  %-6s %s", t, results[t])

    finished = datetime.now(timezone.utc).isoformat(timespec="seconds")
    logger.info("[%s] done (%d errors)", finished, len(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
