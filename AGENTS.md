# AGENTS.md

This file provides guidance for AI coding assistants working with this repository.

## Project Overview

AI Stock Analyzer and Portfolio Tracker using TimescaleDB, Ollama, yfinance, Jupyter, and Grafana. See [DEVELOPMENT.md](DEVELOPMENT.md) for comprehensive project details, architecture, and running instructions.

## Quick Start

- Copy `.env.example` to `.env` and set credentials
- Run `docker compose up -d` to start all services (TimescaleDB, Ollama, Jupyter, Grafana, cron)
- Populate the database: execute the Python code block in [DEVELOPMENT.md](DEVELOPMENT.md#running-the-project)
- Access dashboards: Jupyter at http://localhost:8889 (open `dashboard.ipynb`), Grafana at http://localhost:3002

## Key Architectural Decisions

- **Database:** All interactions via `src.database.get_engine()` (cached SQLAlchemy engine)
- **Pure Logic:** `src.portfolio.py`, `src.alerts.py`, `src.buffett.py` contain no side effects; test with pytest
- **Portfolio Changes:** Update `src.config.PORTFOLIO` dict; also update Grafana dashboard JSON WHERE clauses in `grafana/provisioning/dashboards/stock-analyzer.json`
- **Cron Jobs:** Pure Python scheduler in `scripts/cron_loop.py`; edit constants for schedule changes, restart cron service
- **AI Analysis:** Ollama HTTP API with 5s connect / 600s read timeouts; graceful fallbacks on errors

## Conventions

- **Imports:** Use relative imports within src/; absolute from src/ in scripts/
- **Error Handling:** Scripts exit non-zero on failures; alerts persist even if email fails
- **Timestamps:** UTC in DB, ET for market hours (zoneinfo for DST)
- **Git:** Run `bash scripts/setup-git-filters.sh` once per clone to strip notebook outputs
- **Testing:** `python -m pytest tests/` covers core logic; rebuild fixtures with `python tests/fixtures/build_fixture.py`

## Build/Test Commands

- No build step; Python project with Docker services
- Test: `python -m pytest tests/ -v`
- Lint/format: Not configured; follow PEP 8

## Potential Pitfalls

- yfinance 0.2+ returns MultiIndex columns; handled in `src.data_fetcher.py`
- Grafana datasource conflicts: Remove volume and restart if UID error
- Port conflicts: Check `docker ps` for stale containers
- Capitol Trades scraper: Use `--debug` if site changes break parsing

## Custom Skills

- `ideal-portfolio`: Returns reference portfolio allocations (60/40 or Buffett-style) for comparison

When making changes, run tests and validate in Jupyter/Grafana. For portfolio updates, ensure Grafana queries match new holdings.</content>
<parameter name="filePath">/home/sapingo/trader/AGENTS.md