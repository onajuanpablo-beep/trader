# Portfolio Update Skill

## Description

Automates updating portfolio holdings in the trader project. When holdings change, this skill updates `src/config.py` and `grafana/provisioning/dashboards/stock-analyzer.json` to keep all components synchronized.

## Workflow

1. **Extract Holdings:** Parse the user's request to identify new or modified holdings (ticker, shares, cost basis).

2. **Update Config File:** Modify the `PORTFOLIO` dict in `src/config.py` with the new holdings.

3. **Update Grafana Dashboard:** Update the `WHERE ticker IN (...)` clauses in `grafana/provisioning/dashboards/stock-analyzer.json` to include all current holdings.

4. **Validate Changes:** Run `python -m pytest tests/` to ensure no regressions, and suggest restarting Grafana if needed.

## Usage

Invoke this skill when the user wants to change portfolio holdings, such as "add 20 shares of TSLA at $200 cost" or "remove NVDA from portfolio".

## Arguments

- **holdings_changes**: A dict or list of changes, e.g., {"TSLA": {"shares": 20, "cost_basis": 200.0}}

## Completion Checks

- Config file updated correctly.
- Grafana JSON updated with correct tickers.
- Tests pass.
- User notified to restart services if necessary.