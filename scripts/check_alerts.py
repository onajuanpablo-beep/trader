"""
One-shot alert runner for cron. Detects rising-edge price/cost transitions
and sends one email summarizing all triggers. Always persists the new
state, even when SMTP isn't configured, so reconfiguring email later
doesn't suddenly fire historic edges.

Flags:
  --test  Send a verification email regardless of state.
  --live  Pull intraday quotes from yfinance instead of stock_prices, so the
          every-30-min market-hours run sees fresh data.
"""
import logging
import sys
from datetime import datetime, timezone

from src import setup_logging
from src.alerts import detect_rising_edges
from src.config import PRICE_PAID
from src.database import get_engine, init_price_alert_state_table
from src.live_prices import get_live_prices
from src.notifications import is_configured, send_email

logger = logging.getLogger("check_alerts")


def _format_alert_body(alerts) -> str:
    lines = [
        "The current price has crossed above your cost basis on the following holdings:",
        "",
    ]
    for a in alerts:
        gain_pct = (a.ratio - 1.0) * 100
        lines.append(
            f"  {a.ticker:<6} current ${a.current_price:>9,.2f}  "
            f"paid ${a.price_paid:>9,.2f}  ratio {a.ratio:.4f}  "
            f"({gain_pct:+.2f}%)"
        )
    lines.extend(["", "— trader alert"])
    return "\n".join(lines)


def main() -> int:
    setup_logging()
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    logger.info("[%s] starting", started)

    engine = get_engine()
    init_price_alert_state_table(engine)

    if "--test" in sys.argv:
        ok = send_email(
            subject="[trader] test email",
            body="If you're reading this, the SMTP path works.\n",
        )
        logger.info("test send result: %s", ok)
        return 0 if ok else 1

    live_prices = None
    if "--live" in sys.argv:
        live_prices = get_live_prices(sorted(PRICE_PAID))
        logger.info("live prices: %s", live_prices)
        missing = [t for t in PRICE_PAID if t not in live_prices]
        if missing:
            logger.warning("live fetch missing %s; those tickers will be skipped", missing)

    alerts = detect_rising_edges(engine, PRICE_PAID, latest_prices=live_prices)
    if not alerts:
        logger.info("no rising-edge transitions")
        return 0

    logger.info("%d rising-edge alert(s):", len(alerts))
    for a in alerts:
        logger.info("  %s ratio=%.4f (current=%s, paid=%s)", a.ticker, a.ratio, a.current_price, a.price_paid)

    if not is_configured():
        logger.warning("SMTP not configured; alerts detected but not delivered")
        return 0

    subject = f"[trader] {len(alerts)} holding(s) crossed above cost basis"
    sent = send_email(subject=subject, body=_format_alert_body(alerts))
    return 0 if sent else 1


if __name__ == "__main__":
    sys.exit(main())
