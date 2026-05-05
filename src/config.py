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

DEFAULT_PORTFOLIO_SHARES = {
    "AAPL":   50.994,
    "NOC":    15,
    "JOBY":   33,
    "NVDA":   27,
    "KHC":    54,
    "TSM":     8.188,
    "DIA":    10.516,
    "SPY":     6.709,
    "RKLB":   87,
    "IJR":    68.178,
    "QQQ":    42.495,
    # watchlist only
    "MSFT":    0,
    "GOOGL":   0,
    "AMZN":    0,
    "META":    0,
    "TSLA":    0,
    "JPM":     0,
    "V":      76,
    "UNH":     0,
}

CASH_BALANCE = 7.84
