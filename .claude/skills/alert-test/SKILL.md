# Alert Test Skill

## Description

Tests the price/cost alert system by simulating market conditions that trigger notifications. Validates rising-edge detection, email delivery, and deduplication logic without affecting live data.

## Workflow

1. **Set Up Test Data:** Insert mock stock prices into the database that cross the PRICE_PAID thresholds for test holdings.

2. **Run Alert Check:** Execute `scripts/check_alerts.py` (or `--live` for intraday simulation) to process alerts.

3. **Verify Output:** Check logs for alert detection and confirm email notifications are sent (if SMTP configured).

4. **Clean Up:** Remove test data from the database to avoid polluting live state.

## Usage

Invoke when testing alert logic, SMTP configuration, or after changes to `src/alerts.py` or `src/notifications.py`. Use `--test` flag for a simple email verification without price simulation.

## Arguments

- **test_holdings**: List of tickers to test (defaults to DEFAULT_PORTFOLIO_SHARES).
- **price_offset**: Percentage above/below cost to simulate (e.g., 1.05 for 5% above).
- **use_live**: Boolean to use yfinance intraday quotes instead of DB prices.

## Completion Checks

- Alerts detected for expected holdings.
- No false positives for non-crossing prices.
- Email sent successfully (check SMTP logs).
- Test data cleaned up.