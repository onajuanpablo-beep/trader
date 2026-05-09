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
import sys
from datetime import datetime, timezone

from src.alerts import detect_rising_edges
from src.config import PRICE_PAID
from src.database import get_engine, init_price_alert_state_table
from src.live_prices import get_live_prices
from src.notifications import is_configured, send_email


def _format_alert_body(alerts) -> str:
    lines = [
        "The current price has crossed above your cost basis on the following holdings:",
        "",
    ]
    for a in alerts:
        gain = (a.current_price - a.price_paid) * 1
        gain_pct = (a.ratio - 1.0) * 100
        lines.append(
            f"  {a.ticker:<6} current ${a.current_price:>9,.2f}  "
            f"paid ${a.price_paid:>9,.2f}  ratio {a.ratio:.4f}  "
            f"({gain_pct:+.2f}%)"
        )
    lines.extend(["", "— trader alert"])
    return "\n".join(lines)


def main() -> int:
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[{started}] check_alerts: starting", flush=True)

    engine = get_engine()
    init_price_alert_state_table(engine)

    if "--test" in sys.argv:
        ok = send_email(
            subject="[trader] test email",
            body="If you're reading this, the SMTP path works.\n",
        )
        print(f"[check_alerts] test send result: {ok}", flush=True)
        return 0 if ok else 1

    live_prices = None
    if "--live" in sys.argv:
        live_prices = get_live_prices(sorted(PRICE_PAID))
        print(f"[check_alerts] live prices: {live_prices}", flush=True)
        missing = [t for t in PRICE_PAID if t not in live_prices]
        if missing:
            print(f"[check_alerts] live fetch missing {missing}; those tickers will be skipped", flush=True)

    alerts = detect_rising_edges(engine, PRICE_PAID, latest_prices=live_prices)
    if not alerts:
        print("[check_alerts] no rising-edge transitions", flush=True)
        return 0

    print(f"[check_alerts] {len(alerts)} rising-edge alert(s):", flush=True)
    for a in alerts:
        print(f"  {a.ticker} ratio={a.ratio:.4f} (current={a.current_price}, paid={a.price_paid})", flush=True)

    if not is_configured():
        print("[check_alerts] SMTP not configured; alerts detected but not delivered", flush=True)
        return 0

    subject = f"[trader] {len(alerts)} holding(s) crossed above cost basis"
    sent = send_email(subject=subject, body=_format_alert_body(alerts))
    return 0 if sent else 1


if __name__ == "__main__":
    sys.exit(main())
