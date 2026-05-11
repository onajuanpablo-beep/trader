# Trader

AI stock analyzer and portfolio tracker. Jupyter dashboard backed by TimescaleDB for historical prices, `yfinance` for data, Ollama (`0xroyce/plutus`) for local AI analysis, and Grafana for persistent dashboards.

## Quick start

```bash
cp .env.example .env       # set DB_PASSWORD at minimum
bash scripts/setup-git-filters.sh   # one-time, strips notebook outputs at commit
docker compose up -d
```

Populate the price DB (run once before dashboards have data):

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

Open:

- Jupyter dashboard: <http://localhost:8889> → `dashboard.ipynb`
- Grafana: <http://localhost:3002> (admin / admin)

Host ports are remapped (`8889 → 8888`, `3002 → 3000`, `5433 → 5432`, `11435 → 11434`) to avoid clashing with other local projects.

## Buffett scorecard

Separate pipeline from the price DB — uses `yfinance` fundamentals, no TimescaleDB:

```bash
python fetch_buffett_data.py && python buffett_score.py
```

`fetch_buffett_data.py` writes `$TMPDIR/buffett_raw.json`; `buffett_score.py` reads it and prints a 12-tenet scorecard. See `src/buffett.py` for the scoring logic.

## Layout

```
src/
  config.py         # .env loading, TICKERS, DEFAULT_PORTFOLIO_SHARES, CASH_BALANCE
  database.py       # get_engine(), init_table()
  data_fetcher.py   # update_stock_data() — yfinance → TimescaleDB
  portfolio.py      # pure: prices, holdings, returns, equity curve
  ai_analysis.py    # Ollama HTTP client
  buffett.py        # 12-tenet scorecard logic
dashboard.ipynb     # main UI
fetch_buffett_data.py  # entry point — pulls fundamentals
buffett_score.py       # entry point — prints scorecard
tests/                 # pytest suite
grafana/provisioning/  # auto-provisioned datasource + dashboard
```

## Environment

`.env` (copy from `.env.example`):

- `DB_PASSWORD` — required
- `JUPYTER_TOKEN` — optional; auto-generated if blank
- `GRAFANA_ADMIN_PASSWORD` — defaults to `admin`

## Stop

```bash
docker compose down       # preserves data volumes
```

## More

- `DEVELOPMENT.md` — architecture notes and known gotchas (yfinance MultiIndex, Grafana datasource UID conflict, etc.)
- `GRAFANA.md` — dashboard customization
