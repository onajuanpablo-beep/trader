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
# (price-tracked, no position).
DEFAULT_PORTFOLIO_SHARES = {
    "JOBY":   33,
    "NOC":    15,
    "V":      76,
}

# Average cost basis per share for each holding. Used for the price/cost ratio
# panel and the rising-edge alert that fires when current price first crosses
# above the price paid.
PRICE_PAID = {
    "JOBY":  14.38,
    "NOC":  592.53,
    "V":    321.45,
}

CASH_BALANCE = 82735.41
