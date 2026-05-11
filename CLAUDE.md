# Claude context for Trader

This is an AI Stock Analyzer and Portfolio Tracker. It combines real-time and historical market data with AI-driven analysis and automated alerts.

## Tech Stack

- **Database**: TimescaleDB (PostgreSQL extension) for historical price storage
- **AI Engine**: Ollama running locally with `0xroyce/plutus` model (5s connect / 600s read timeout)
- **Data Source**: `yfinance` for market data and fundamentals
- **Dashboard**: Jupyter notebook (`dashboard.ipynb`) with ipywidgets + Plotly
- **Visualization**: Grafana at `http://localhost:3002` with auto-provisioned datasource + dashboard
- **Scheduler**: Pure Python scheduler (`scripts/cron_loop.py`) for cron-like jobs
- **Config**: Python-dotenv (`.env` file, never committed)

## Running the Project

```bash
docker compose up -d                 # Start TimescaleDB, Ollama, Jupyter, Grafana, cron
docker compose logs -f cron         # Watch scheduler
docker compose down                 # Stop (preserves data)
```

Populate database once before dashboards have data:
```bash
docker compose exec jupyter python -c "
from src.database import get_engine, init_table
from src.data_fetcher import update_stock_data
from src.config import TICKERS
engine = get_engine()
init_table(engine)
print(update_stock_data(engine, TICKERS))
"
```

Access dashboards:
- **Jupyter**: http://localhost:8889 → `dashboard.ipynb`
- **Grafana**: http://localhost:3002 (admin / admin)

## Portfolio Configuration

Edit `.env` and `src/config.py`:

- `TICKERS` — list of stock symbols to track (from yfinance)
- `DEFAULT_PORTFOLIO_SHARES` — dict mapping ticker → # of shares held
- `CASH_BALANCE` — current cash position (for returns calculation)
- `PRICE_PAID` — dict mapping ticker → purchase price (triggers alerts when crossed)

Update Grafana dashboard JSON WHERE clauses in `grafana/provisioning/dashboards/stock-analyzer.json` when portfolio changes.

## Market Hours & Timezones

- **NYSE hours**: Mon-Fri 9:30-16:00 ET (daylight-aware via `zoneinfo`)
- **UTC storage**: All timestamps in DB are UTC
- **ET for schedules**: Market hours logic uses `America/New_York`

## Scheduled Jobs

### Daily Schedule (Mon-Fri 21:30 UTC = ~30 min after NYSE close)

1. `scripts/refresh_prices.py` — call `update_stock_data()` for all tickers
2. `scripts/refresh_capitol_trades.py` — scrape capitoltrades.com via Playwright/Chromium
3. `scripts/check_alerts.py` — check holdings against `PRICE_PAID`; email on rising-edge

### Intraday Schedule (every 30 min, Mon-Fri NYSE hours)

1. `scripts/check_alerts.py --live` — use yfinance intraday quotes (via `src/live_prices.py`)

Alert state is shared across both schedules; you get **one email per price crossing**, not per schedule hit.

## Code Organization

### Pure Functions (no side effects)

- `src/portfolio.py` — price lookups, returns, equity curve
- `src/buffett.py` — 12-tenet scorecard logic
- `src/alerts.py` — alert state transitions

**Test these via pytest** (`python -m pytest tests/`). Rebuild golden fixtures: `python tests/fixtures/build_fixture.py`.

### Side Effects (database, email, API calls)

- `src/data_fetcher.py` — yfinance → TimescaleDB (handles MultiIndex columns)
- `src/ai_analysis.py` — Ollama HTTP client (with fallback on timeout)
- `src/notifications.py` — SMTP email
- `scripts/refresh_*.py` — entry points for cron jobs

**Exit non-zero on per-ticker errors** so failures surface in logs. Alerts persist even if email fails.

### Key Conventions

- Use relative imports within `src/`; absolute from `src/` in scripts
- All DB interactions via `src.database.get_engine()` (cached SQLAlchemy engine)
- Timestamps: UTC in DB, ET for market logic
- Port remapping: Jupyter `8889→8888`, Grafana `3002→3000`, TimescaleDB `5433→5432`, Ollama `11435→11434`

## Buffett Scorecard

Separate pipeline from price DB; uses yfinance fundamentals:

```bash
python fetch_buffett_data.py    # Fetch fundamentals → $TMPDIR/buffett_raw.json
python buffett_score.py         # Score → print 12-tenet scorecard
```

See `src/buffett.py` for scoring logic.

## Using Spec Kit with Trader

This project is initialized with Spec Kit. Use skills to drive features and refactoring:

- `/speckit-specify` — document new trading features (e.g., "Add portfolio rebalancing")
- `/speckit-plan` — architect improvements (e.g., "Refactor yfinance handling")
- `/speckit-tasks` — break work into sprints
- `/speckit-constitution` — define trading principles and risk governance

See [AGENTS.md](AGENTS.md) for broader guidance.

## Common Commands

```bash
# Test
python -m pytest tests/ -v

# Refresh prices on demand
docker compose exec cron python scripts/refresh_prices.py

# Run Capitol Trades scraper on demand
docker compose exec cron python scripts/refresh_capitol_trades.py

# Test email alert
docker compose exec cron python scripts/check_alerts.py --test

# Watch cron scheduler
docker compose logs -f cron

# Tail Jupyter
docker compose logs -f jupyter
```

## Known Gotchas

1. **yfinance MultiIndex**: 0.2+ returns MultiIndex columns; handled in `src/data_fetcher.py`
2. **Grafana UID conflict**: Remove volume and restart if datasource UID error
3. **Port conflicts**: Check `docker ps` for stale containers if ports won't bind
4. **Capitol Trades scraper**: Uses `--debug` flag to log parsed payload shapes if site structure changes
5. **Git filters**: Run `bash scripts/setup-git-filters.sh` once per clone to strip notebook outputs at commit
