"""
One-shot Capitol Trades refresh for cron. Scrapes recent congressional
trades for every ticker in DEFAULT_PORTFOLIO_SHARES and upserts them into
congressional_trades. Logs per-ticker counts; exits non-zero if any ticker
errored, so failures surface in `docker compose logs cron`.
"""
import sys
from datetime import datetime, timezone

from src.capitol_trades import refresh_capitol_trades
from src.config import DEFAULT_PORTFOLIO_SHARES
from src.database import get_engine, init_congressional_trades_table


def main() -> int:
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    tickers = sorted(DEFAULT_PORTFOLIO_SHARES.keys())
    print(f"[{started}] refresh_capitol_trades: starting for {len(tickers)} tickers", flush=True)

    engine = get_engine()
    init_congressional_trades_table(engine)
    debug = "--debug" in sys.argv
    results = refresh_capitol_trades(engine, tickers, debug=debug)

    errors = {t: r for t, r in results.items() if isinstance(r, str)}
    for t in sorted(results):
        print(f"  {t:<6} {results[t]}", flush=True)

    finished = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[{finished}] refresh_capitol_trades: done ({len(errors)} errors)", flush=True)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
