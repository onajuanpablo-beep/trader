from unittest.mock import MagicMock, patch

import requests


def _ok_resp(text):
    """Build a fake successful Ollama response."""
    r = MagicMock()
    r.json.return_value = {"response": text}
    r.raise_for_status.return_value = None
    return r


# ── analyze_stock ───────────────────────────────────────────────────────────

def test_analyze_stock_no_prices():
    from src.ai_analysis import analyze_stock
    assert analyze_stock("AAPL", []) == "No price data available."


def test_analyze_stock_all_none_closes():
    from src.ai_analysis import analyze_stock
    records = [{"close": None}, {"close": None}]
    assert analyze_stock("AAPL", records) == "No price data available."


def test_analyze_stock_filters_none_and_builds_prompt():
    from src.ai_analysis import analyze_stock
    records = [{"close": 100.0}, {"close": None}, {"close": 102.0}]
    with patch("src.ai_analysis.requests.post", return_value=_ok_resp("ok")) as p:
        result = analyze_stock("AAPL", records)
    assert result == "ok"
    body = p.call_args.kwargs["json"]
    prompt = body["prompt"]
    # Two valid closes survive; latest is the last list element (102), high/low span them.
    assert "last 2 trading days" in prompt
    assert "Latest close: $102.00" in prompt
    assert "high: $102.00" in prompt
    assert "low: $100.00" in prompt
    assert "AAPL" in prompt


# ── analyze_portfolio ──────────────────────────────────────────────────────

def test_analyze_portfolio_includes_holdings_and_returns():
    from src.ai_analysis import analyze_portfolio
    holdings = [
        {"ticker": "AAPL", "shares": 10, "price": 100.0, "value": 1000.0},
        {"ticker": "CASH", "shares": 1, "price": 7.84, "value": 7.84},
    ]
    returns = [{"ticker": "AAPL", "return_pct": 5.5}]
    with patch("src.ai_analysis.requests.post", return_value=_ok_resp("done")) as p:
        result = analyze_portfolio(holdings, 1007.84, returns)
    assert result == "done"
    prompt = p.call_args.kwargs["json"]["prompt"]
    assert "$1,007.84" in prompt
    assert "AAPL: 10 shares" in prompt
    assert "CASH" in prompt
    assert "AAPL: 5.5%" in prompt


# ── _generate request shape ────────────────────────────────────────────────

def test_generate_posts_to_ollama_with_expected_payload():
    from src.ai_analysis import _generate
    with patch("src.ai_analysis.requests.post", return_value=_ok_resp("hi")) as p:
        result = _generate("hello")
    assert result == "hi"
    args, kwargs = p.call_args.args, p.call_args.kwargs
    assert args[0].endswith("/api/generate")
    assert kwargs["json"] == {"model": "0xroyce/plutus", "prompt": "hello", "stream": False}
    # (connect, read) timeout — fail fast on connect, allow long inference.
    assert kwargs["timeout"] == (5, 600)


# ── _generate error paths (the friendly-message contract) ──────────────────

def test_generate_connect_timeout_returns_fast_fail_message():
    from src.ai_analysis import _generate
    with patch("src.ai_analysis.requests.post", side_effect=requests.exceptions.ConnectTimeout()):
        result = _generate("p")
    assert "did not respond within 5s" in result


def test_generate_connection_error_returns_unreachable_message():
    from src.ai_analysis import _generate
    with patch("src.ai_analysis.requests.post", side_effect=requests.exceptions.ConnectionError("nope")):
        result = _generate("p")
    assert "cannot reach Ollama" in result


def test_generate_read_timeout_returns_inference_timeout_message():
    from src.ai_analysis import _generate
    with patch("src.ai_analysis.requests.post", side_effect=requests.exceptions.ReadTimeout()):
        result = _generate("p")
    assert "longer than 600s" in result


def test_generate_http_error_returns_ai_error_message():
    from src.ai_analysis import _generate
    bad = MagicMock()
    bad.raise_for_status.side_effect = requests.exceptions.HTTPError("500 Internal")
    with patch("src.ai_analysis.requests.post", return_value=bad):
        result = _generate("p")
    assert result.startswith("AI error:")


def test_generate_missing_response_field_returns_empty_string():
    from src.ai_analysis import _generate
    r = MagicMock()
    r.json.return_value = {}  # no "response" key
    r.raise_for_status.return_value = None
    with patch("src.ai_analysis.requests.post", return_value=r):
        assert _generate("p") == ""
