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
    "AAPL", "MSFT", "GOOGL", "AMZN", "META",
    "TSLA", "JPM", "V", "UNH", "KHC", "NOC", "NVDA", "RKLB",
]

# KHC, NOC, NVDA are watchlist-only; set shares to 0 to exclude from portfolio value
DEFAULT_PORTFOLIO_SHARES = {
    "AAPL": 10,
    "MSFT": 8,
    "GOOGL": 5,
    "AMZN": 6,
    "META": 7,
    "TSLA": 4,
    "JPM": 12,
    "V": 9,
    "UNH": 3,
    "KHC": 0,
    "NOC": 0,
    "NVDA": 0,
    "RKLB": 87,
}
