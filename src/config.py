import os
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "trader")
DB_USER = os.getenv("DB_USER", "trader")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA",
    "JPM", "V", "UNH", "KHC", "NOC", "NVDA",
    "RKLB", "JOBY", "TSM", "DIA", "SPY", "IJR", "QQQ",
]

# Active holdings only. Tickers in TICKERS but absent here are watchlist-only
# (price-tracked, no position). `cost_basis` is the average price paid per share,
# used by the price/cost ratio panel and the rising-edge alert.
# Single source of truth — DEFAULT_PORTFOLIO_SHARES and PRICE_PAID below are
# derived so they cannot drift apart.
PORTFOLIO = {
    "JOBY": {"shares": 33, "cost_basis":  14.38},
    "NOC":  {"shares": 15, "cost_basis": 592.53},
    "V":    {"shares": 76, "cost_basis": 321.45},
}

DEFAULT_PORTFOLIO_SHARES = {t: p["shares"]     for t, p in PORTFOLIO.items()}
PRICE_PAID               = {t: p["cost_basis"] for t, p in PORTFOLIO.items()}

CASH_BALANCE = 82735.41
