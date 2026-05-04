# Grafana Dashboard Setup

## Overview

The Stock Analyzer includes a pre-configured Grafana dashboard for monitoring your portfolio and stock prices. The dashboard connects directly to TimescaleDB and displays:

- **Portfolio Value Over Time** — Equity curve for your holdings
- **Top 5 Stock Prices** — Real-time tracking of major positions
- **30-Day Returns** — Color-coded return percentages for all tracked stocks
- **Portfolio Holdings Distribution** — Pie chart of capital allocation
- **Daily Price Range** — Volatility indicator (High - Low) for portfolio holdings

## Quick Start

1. **Start all services** (including Grafana):
   ```bash
   docker compose up -d
   ```

2. **Access Grafana** at `http://localhost:3000`
   - Default username: `admin`
   - Default password: `admin` (or value of `$GRAFANA_ADMIN_PASSWORD` in `.env`)

3. **Configure TimescaleDB connection** (auto-provisioned):
   - Navigate to **Configuration** → **Data Sources**
   - TimescaleDB should already be configured and marked as default
   - Test the connection; it should show "Database connected"

4. **View the dashboard**:
   - Go to **Dashboards** → **Browse**
   - Select **Stock Analyzer Dashboard** from the "Stock Dashboards" folder
   - Refresh rate is set to 30 seconds; adjust in dashboard settings if needed

## Customizing the Dashboard

### Change Refresh Rate
1. Open the dashboard
2. Click **Dashboard Settings** (gear icon, top-right)
3. Set "Refresh" to your preferred interval (30s, 1m, 5m, etc.)

### Modify Queries
All panels use raw SQL queries that can be edited:
1. Click the panel title → **Edit**
2. Scroll to the **Query** section
3. Modify the SQL query as needed (e.g., change ticker list, time range, calculation)
4. Click **Run** to preview, then **Save**

### Add New Panels
1. Click **Add panel** → **Add a new panel**
2. Choose **TimescaleDB** as the data source
3. Write a SQL query against `stock_prices` table
4. Configure visualization (timeseries, table, pie chart, etc.)

## Environment Variables

In your `.env` file, you can customize:

```env
# Grafana admin password (default: admin)
GRAFANA_ADMIN_PASSWORD=your-secure-password
```

After changing the password, restart Grafana:
```bash
docker compose restart grafana
```

## Database Schema Reference

The Grafana queries use the `stock_prices` table:

| Column | Type | Description |
|--------|------|-------------|
| time | TIMESTAMPTZ | Date/time of the price (indexed) |
| ticker | TEXT | Stock symbol (e.g., AAPL, MSFT) |
| open | DOUBLE PRECISION | Opening price |
| high | DOUBLE PRECISION | High price |
| low | DOUBLE PRECISION | Low price |
| close | DOUBLE PRECISION | Closing price |
| volume | BIGINT | Trading volume |

**Primary Key:** `(time, ticker)` — Each ticker has one price per time point.

## Troubleshooting

### Dashboard shows "No Data"
- Ensure the Jupyter notebook has run `update_stock_data()` to populate the database
- Check that `docker compose logs timescaledb` shows the database is healthy
- Verify the TimescaleDB data source in Grafana is connected

### Connection Failed
- Confirm TimescaleDB is running: `docker compose ps | grep timescaledb`
- Check credentials in `docker-compose.yml` match your `.env` file
- Review logs: `docker compose logs grafana`

### Grafana won't start
- Ensure port 3000 is available
- Check `docker compose logs grafana` for errors
- Verify `grafana/provisioning/` directories exist and are readable

## Integration with Jupyter Dashboard

Both the Jupyter notebook (`dashboard.ipynb`) and Grafana share the same database:
- **Jupyter:** Real-time interactive analysis and AI-driven insights
- **Grafana:** Time-series monitoring and historical trends

Run both simultaneously for complete visibility into your portfolio!

## Stopping Services

```bash
docker compose down
```

This stops all services but preserves data in named volumes (`grafana_data`, `timescale_data`, `ollama_data`).

To reset Grafana (delete dashboards, users, etc.):
```bash
docker volume rm trader_grafana_data
```
