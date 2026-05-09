# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Stock Analyzer and Portfolio Tracker. Uses a local Jupyter notebook dashboard backed by TimescaleDB for historical price storage, `yfinance` for data fetching, Ollama (model `0xroyce/plutus`) for local AI analysis, Plotly + ipywidgets for interactive UI, and Grafana for persistent dashboards.

## Stack

- **Database:** TimescaleDB (PostgreSQL extension) via Docker
- **AI:** Ollama running locally with the `0xroyce/plutus` model
- **Data:** yfinance for price fetching
- **UI:** Jupyter notebook (`dashboard.ipynb`) with ipywidgets widgets
- **Visualization:** Plotly (notebook), Grafana (persistent dashboards at `http://localhost:3002`)
- **Config:** python-dotenv, credentials in `.env` (never committed)

## Running the Project

Start all services (TimescaleDB, Ollama, Jupyter, Grafana, cron):
```bash
docker compose up -d
```

Populate the database (must be run at least once before dashboards show data):
```bash
docker compose exec jupyter python -c "
from src.database import get_engine, init_table
from src.data_fetcher import update_stock_data
from src.config import TICKERS
engine = get_engine()
init_table(engine)
results = update_stock_data(engine, TICKERS)
for ticker, count in results.items():
    print(f'{ticker}: {count}')
"
```

Open the Jupyter dashboard at `http://localhost:8889`, then open `dashboard.ipynb`.
Open the Grafana dashboard at `http://localhost:3002` (login: `admin` / `admin`).

Host ports differ from the in-container ports because they were remapped to avoid conflicts with another local project. The mapping is: jupyter `8889 → 8888`, grafana `3002 → 3000`, timescaledb `5433 → 5432`, ollama `11435 → 11434`.

Stop services:
```bash
docker compose down
```

### Daily refresh jobs (cron sidecar)

The `cron` service runs its own image (`trader-cron:v1`, built from `.docker/cron/Dockerfile` on top of `mcr.microsoft.com/playwright/python` so Chromium is available for the Capitol Trades scraper). It runs `scripts/cron_loop.py`, a pure-Python scheduler that sleeps until the next Mon-Fri 21:30 UTC (~30 min after NYSE close) and runs each job in `DAILY_JOBS` in order:

1. `scripts/refresh_prices.py` — calls `update_stock_data()` across all `TICKERS`.
2. `scripts/refresh_capitol_trades.py` — scrapes capitoltrades.com via Playwright/Chromium for every ticker in `DEFAULT_PORTFOLIO_SHARES`, upserts into `congressional_trades`.

Each job exits non-zero on any per-ticker error so failures surface in the logs.

```bash
docker compose logs -f cron        # tail the schedule + run output
docker compose exec cron python scripts/refresh_prices.py            # run prices on demand
docker compose exec cron python scripts/refresh_capitol_trades.py    # run trade scraper on demand
docker compose exec cron python scripts/refresh_capitol_trades.py --debug  # log captured payload shapes
```

Schedule constants live at the top of `scripts/cron_loop.py` (`RUN_HOUR_UTC`, `RUN_MIN_UTC`, `DAILY_JOBS`). To change cadence or add a job, edit those — no compose changes needed.

### Capitol Trades scraper

`src/capitol_trades.py` uses Playwright (Chromium) because `bff.capitoltrades.com` is behind a CloudFront WAF that 503s plain HTTP. The scraper opens each ticker's page, listens for bff JSON responses, normalizes them, and upserts into `congressional_trades`. The schema uses `UNIQUE NULLS NOT DISTINCT` (Postgres 15+) on `(politician, ticker, traded_date, transaction_type, amount_label)` so daily reruns are idempotent. The scraper's field mapping is defensive — bff response shape is undocumented, so `_normalize_record()` tries multiple key paths. If a future site change empties the table, run with `--debug` to log captured payload shapes.

After a fresh clone, run once to enable the notebook-output git filter:
```bash
bash scripts/setup-git-filters.sh
```
Without this, every notebook re-run produces a noisy diff. The filter (`scripts/nbstripout.py` referenced from `.gitattributes`) clears `outputs` and `execution_count` from `.ipynb` files at commit time. Filter config lives in `.git/config` so it's per-clone, not committed.

## Source Layout

```
src/
  config.py         # DB connection config from .env, TICKERS list, DEFAULT_PORTFOLIO_SHARES
  database.py       # get_engine(), init_table() — TimescaleDB setup
  data_fetcher.py   # update_stock_data(engine, tickers) — yfinance fetch + dedup
  portfolio.py      # Pure logic: prices, holdings, 30-day returns, equity curve
  ai_analysis.py    # analyze_stock(), analyze_portfolio() via Ollama HTTP API
  capitol_trades.py # Playwright scraper for capitoltrades.com per ticker
dashboard.ipynb     # Main UI — imports from src/, renders ipywidgets
fetch_buffett_data.py  # Pulls fundamentals from yfinance → /tmp/buffett_raw.json
buffett_score.py       # Reads /tmp/buffett_raw.json and prints a 12-tenet scorecard
tests/              # pytest suite (currently only portfolio logic)
scripts/
  cron_loop.py              # weekday scheduler that fires DAILY_JOBS at 21:30 UTC
  refresh_prices.py         # one-shot price refresh job
  refresh_capitol_trades.py # one-shot Capitol Trades scrape job
  nbstripout.py             # notebook-output stripper (git clean filter)
  setup-git-filters.sh      # one-time wiring of the stripout filter
grafana/
  provisioning/
    datasources/timescaledb.yml   # Auto-provisions TimescaleDB connection
    dashboards/stock-analyzer.json  # Main Grafana dashboard definition
docker-compose.yml  # timescaledb + ollama + jupyter + grafana + cron services
.env.example        # Template; copy to .env and fill in credentials
```

## Key Architectural Notes

- All DB interaction goes through `database.get_engine()` which reads credentials from `.env` via `python-dotenv`.
- `data_fetcher.update_stock_data()` deduplicates rows before insert to avoid duplicates on repeated runs. **`data_fetcher.py` has no `__main__` block** — it must be called programmatically (see the populate command above).
- `portfolio.py` has no side effects — pure functions only, no DB calls. The notebook wires data flow together.
- Ollama is called via HTTP (not a Python SDK); `ai_analysis.py` handles prompt construction and response parsing.
- `TICKERS` in `config.py` contains 19 symbols. Active holdings live in `DEFAULT_PORTFOLIO_SHARES` (currently JOBY, NOC, V); the rest are watchlist-only (price-tracked, no position). To move a ticker between the two, add or remove the `DEFAULT_PORTFOLIO_SHARES` entry — there's no longer a redundant "0 shares" convention.
- Dashboards are scoped to the active holdings: the Jupyter notebook drives display widgets off `HOLDINGS = list(DEFAULT_PORTFOLIO_SHARES)`, and the Grafana panels in `stock-analyzer.json` hardcode `WHERE ticker IN ('JOBY','NOC','V')` on each `stock_prices` query. **When you change `DEFAULT_PORTFOLIO_SHARES`, also update the IN clauses in `stock-analyzer.json`** — there's no shared source of truth between Python and Grafana.
- Grafana dashboards are provisioned from files — edits made in the UI are lost on restart unless the JSON file is updated.
- The Buffett scorecard is a **separate data pipeline** from the price DB. `fetch_buffett_data.py` writes `/tmp/buffett_raw.json` from `yfinance.Ticker(...).info` + financial statements; `buffett_score.py` reads that file. Neither uses TimescaleDB. Run order: `python fetch_buffett_data.py && python buffett_score.py`.
- The `cron` sidecar service runs the daily price refresh — see "Daily price refresh" above. It sets `PYTHONPATH=/home/jovyan/work` so scripts under `scripts/` can `from src.* import` without being inside the package root.

## Known Gotchas

### yfinance MultiIndex columns
Newer yfinance versions (0.2+) return MultiIndex columns for single-ticker downloads. `data_fetcher.py` already handles this by flattening before rename:
```python
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)
```

### Grafana datasource UID conflict
If Grafana crashes on start with `data source with the same uid already exists`, wipe the volume and restart:
```bash
docker compose stop grafana && docker compose rm -f grafana
docker volume rm trader_grafana_data
docker compose up -d grafana
```

### Docker network isolation
If a service fails to start (e.g., port conflict), it may start later without joining the compose network, making hostnames like `timescaledb` unresolvable. Fix by reconnecting it:
```bash
docker network connect trader_default <container-name>
```

### Port conflicts from old compose projects
Running `docker compose up` from a different directory with overlapping port mappings will block startup. Check with `docker ps` and stop stale containers first.

### Grafana Angular plugins
`grafana-piechart-panel` is an Angular plugin disabled in modern Grafana. It is removed from `GF_INSTALL_PLUGINS`. Use Grafana's built-in pie chart panel instead.

## Environment Variables (`.env`)

```
DB_HOST=localhost
DB_PORT=5433
DB_NAME=trader
DB_USER=trader
DB_PASSWORD=<secret>
OLLAMA_HOST=http://localhost:11435
```
