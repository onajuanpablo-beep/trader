"""
Minimal weekday scheduler. Sleeps until the next Mon-Fri 21:30 UTC
(~30 min after NYSE close), runs each daily job in order, repeats.

Stdout is line-buffered so `docker compose logs -f cron` stays live.
"""
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

RUN_HOUR_UTC = 21
RUN_MIN_UTC = 30

DAILY_JOBS = [
    "scripts/refresh_prices.py",
    "scripts/refresh_capitol_trades.py",
    "scripts/check_alerts.py",
]


def next_run(now: datetime) -> datetime:
    target = now.replace(hour=RUN_HOUR_UTC, minute=RUN_MIN_UTC, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    while target.weekday() >= 5:  # 5=Sat, 6=Sun
        target += timedelta(days=1)
    return target


def main() -> int:
    while True:
        now = datetime.now(timezone.utc)
        target = next_run(now)
        secs = (target - now).total_seconds()
        print(f"[cron] sleeping {secs:.0f}s until {target.isoformat()}", flush=True)
        time.sleep(secs)
        for job in DAILY_JOBS:
            print(f"[cron] running {job}", flush=True)
            subprocess.run([sys.executable, job], check=False)


if __name__ == "__main__":
    sys.exit(main())
