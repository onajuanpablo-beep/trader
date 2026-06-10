"""
Dual-schedule weekday scheduler.

* Daily slot at 21:30 UTC (Mon-Fri, ~30 min after NYSE close): runs the full
  refresh + alert pipeline (`DAILY_JOBS`).
* Intraday slot every 30 minutes during NYSE market hours (Mon-Fri,
  9:30-16:00 ET): runs `INTRADAY_JOBS` — currently just the live alert check.
  ET is used (not UTC) so DST is handled correctly.

Each job runs under a hard timeout so a single hung subprocess can't stall
subsequent scheduled jobs.
"""
import logging
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from src import setup_logging

ET = ZoneInfo("America/New_York")

DAILY_RUN_HOUR_UTC = 21
DAILY_RUN_MIN_UTC = 30
DAILY_JOBS: list[list[str]] = [
    ["scripts/refresh_prices.py"],
    ["scripts/refresh_capitol_trades.py"],
    ["scripts/check_alerts.py"],
]

MARKET_OPEN_ET = (9, 30)
MARKET_CLOSE_ET = (16, 0)
INTRADAY_JOBS: list[list[str]] = [
    ["scripts/check_alerts.py", "--live"],
]

# Keep under the 30-min intraday cadence so a hung intraday job can't overlap
# the next slot. Daily jobs (esp. Capitol Trades scraper) can pause for long
# Playwright navigations but should still complete inside this budget.
JOB_TIMEOUT_SECS = 20 * 60

logger = logging.getLogger("cron")


def _next_daily(now_utc: datetime) -> datetime:
    target = now_utc.replace(
        hour=DAILY_RUN_HOUR_UTC, minute=DAILY_RUN_MIN_UTC, second=0, microsecond=0
    )
    if target <= now_utc:
        target += timedelta(days=1)
    while target.weekday() >= 5:  # Sat/Sun
        target += timedelta(days=1)
    return target


def _next_intraday(now_utc: datetime) -> datetime:
    """Next Mon-Fri :00 or :30 ET strictly after now, within 9:30-16:00 ET."""
    now_et = now_utc.astimezone(ET)
    candidate = now_et.replace(second=0, microsecond=0)
    # Advance to the next :00 or :30 boundary strictly after now
    if candidate.minute < 30:
        candidate = candidate.replace(minute=30)
    else:
        candidate = (candidate + timedelta(hours=1)).replace(minute=0)
    while candidate <= now_et:
        candidate += timedelta(minutes=30)

    while True:
        if candidate.weekday() < 5:
            open_today = candidate.replace(
                hour=MARKET_OPEN_ET[0], minute=MARKET_OPEN_ET[1], second=0, microsecond=0
            )
            close_today = candidate.replace(
                hour=MARKET_CLOSE_ET[0], minute=MARKET_CLOSE_ET[1], second=0, microsecond=0
            )
            if candidate < open_today:
                candidate = open_today
                continue
            if candidate <= close_today:
                return candidate.astimezone(timezone.utc)
        # Past close or weekend → jump to next morning open and re-check
        candidate = (candidate + timedelta(days=1)).replace(
            hour=MARKET_OPEN_ET[0], minute=MARKET_OPEN_ET[1], second=0, microsecond=0
        )


def _run(jobs: list[list[str]]) -> None:
    for job in jobs:
        logger.info("running %s", " ".join(job))
        try:
            result = subprocess.run(
                [sys.executable, *job],
                check=False,
                timeout=JOB_TIMEOUT_SECS,
            )
        except subprocess.TimeoutExpired:
            logger.warning("job timed out after %ss: %s", JOB_TIMEOUT_SECS, " ".join(job))
            continue
        if result.returncode != 0:
            logger.warning("job exited %d: %s", result.returncode, " ".join(job))


def main() -> int:
    setup_logging()
    while True:
        now = datetime.now(timezone.utc)
        next_daily = _next_daily(now)
        next_intraday = _next_intraday(now)
        if next_intraday < next_daily:
            target, kind, jobs = next_intraday, "intraday", INTRADAY_JOBS
        else:
            target, kind, jobs = next_daily, "daily", DAILY_JOBS
        secs = (target - now).total_seconds()
        logger.info("sleeping %.0fs until %s fire at %s", secs, kind, target.isoformat())
        time.sleep(max(secs, 0))
        _run(jobs)


if __name__ == "__main__":
    sys.exit(main())
