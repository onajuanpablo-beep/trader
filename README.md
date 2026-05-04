# TRADER v2 (improved copy)

This folder is an improved, drop-in copy of the original project. The original project files remain unchanged in the repo root.

## Key improvements vs v1

- Faster ingestion: `src/data_fetcher.py` inserts with `ON CONFLICT DO NOTHING` (no per-ticker timestamp prefetch).
- Safer SQL: `src/portfolio.py` parameterizes the `days` interval.
- More reproducible Jupyter: `docker-compose.yml` builds a Jupyter image with `requirements.txt` installed at build time.
- Safer defaults: Jupyter **no longer disables auth token**; if you don't set a token, the image will generate one.
- Minimal tests: `tests/` + `requirements-dev.txt` (pytest) for portfolio logic.

## Run

From `trader_v2/`:

```bash
docker compose up -d --build
```

Then open the Jupyter URL shown in logs and open `dashboard.ipynb`.

## Common issue: `timescaledb` host not found

If you see an error like “could not translate host name `timescaledb`”, it means you’re running the notebook **outside** Docker.

- If using Docker Jupyter: keep `DB_HOST=timescaledb` (compose sets it automatically).
- If running Jupyter locally: set `DB_HOST=localhost` in `trader_v2/.env`.

## Environment

Copy `.env.example` to `.env` and set at least:

- `DB_PASSWORD`

Optional:

- `JUPYTER_TOKEN` (if you want an explicit token rather than an auto-generated one)

