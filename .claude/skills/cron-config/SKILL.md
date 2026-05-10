# Cron Config Skill

## Description

Updates cron job schedules by modifying constants in `scripts/cron_loop.py` and restarting the cron service. Handles changes to daily run times, market hours, or job frequencies without manual file edits.

## Workflow

1. **Update Constants:** Modify the schedule constants in `scripts/cron_loop.py` (e.g., `DAILY_RUN_HOUR_UTC`, `MARKET_OPEN_ET`, `INTRADAY_JOBS`).

2. **Restart Service:** Run `docker compose restart cron` to reload the Python process with new constants.

3. **Verify Schedule:** Check `docker compose logs cron` to confirm the new schedule is active.

## Usage

Invoke when changing cron timings, such as "set daily run to 22:00 UTC" or "add a new job to intraday schedule".

## Arguments

- **constant_updates**: Dict of constant names to new values (e.g., {"DAILY_RUN_HOUR_UTC": 22, "DAILY_RUN_MIN_UTC": 0}).

## Completion Checks

- Constants updated in file.
- Cron service restarted successfully.
- Logs show updated schedule running.