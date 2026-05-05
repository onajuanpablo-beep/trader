import requests
from src.config import OLLAMA_HOST

_MODEL = "0xroyce/plutus"


def _generate(prompt):
    url = f"{OLLAMA_HOST}/api/generate"
    # (connect, read): fail fast if Ollama is unreachable, but allow long
    # first-inference cold-starts on large models.
    try:
        resp = requests.post(
            url,
            json={"model": _MODEL, "prompt": prompt, "stream": False},
            timeout=(5, 600),
        )
        resp.raise_for_status()
    except requests.exceptions.ConnectTimeout:
        return f"AI unavailable: Ollama at {OLLAMA_HOST} did not respond within 5s."
    except requests.exceptions.ConnectionError as e:
        return f"AI unavailable: cannot reach Ollama at {OLLAMA_HOST} ({e.__class__.__name__})."
    except requests.exceptions.ReadTimeout:
        return "AI timed out: model took longer than 600s to respond."
    except requests.exceptions.HTTPError as e:
        return f"AI error: {e}"
    return resp.json().get("response", "")


def analyze_stock(ticker, price_records):
    prices = [r["close"] for r in price_records if r.get("close") is not None]
    if not prices:
        return "No price data available."
    prompt = (
        f"You are a financial analyst. Analyze {ticker} based on its last {len(prices)} "
        f"trading days of closing prices.\n"
        f"Latest close: ${prices[-1]:.2f}\n"
        f"Period high: ${max(prices):.2f}, low: ${min(prices):.2f}\n"
        f"Provide a brief analysis (3-5 sentences) covering trend, volatility, and outlook."
    )
    return _generate(prompt)


def analyze_portfolio(holdings, total_value, returns):
    holdings_str = "\n".join(
        f"  {h['ticker']}: {h['shares']} shares @ ${h['price']:.2f} = ${h['value']:,.2f}"
        for h in holdings
    )
    returns_str = "\n".join(
        f"  {r['ticker']}: {r['return_pct']:.1f}%" for r in returns
    )
    prompt = (
        f"You are a portfolio manager. Analyze this portfolio:\n\n"
        f"Total value: ${total_value:,.2f}\n\n"
        f"Holdings:\n{holdings_str}\n\n"
        f"30-day returns:\n{returns_str}\n\n"
        f"Provide a concise portfolio review (4-6 sentences) covering "
        f"diversification, performance, and risk."
    )
    return _generate(prompt)
