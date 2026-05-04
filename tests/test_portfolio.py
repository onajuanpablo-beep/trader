import pandas as pd
import pytest
from unittest.mock import MagicMock, patch


def _make_prices(data):
    return pd.DataFrame(data, columns=["ticker", "close", "time"])


def test_compute_holdings_filters_zero_shares():
    from src.portfolio import compute_holdings

    prices = _make_prices([("AAPL", 150.0, "2024-01-01"), ("KHC", 35.0, "2024-01-01")])
    shares = {"AAPL": 10, "KHC": 0}
    result = compute_holdings(prices, shares)

    assert len(result) == 1
    assert result.iloc[0]["ticker"] == "AAPL"
    assert result.iloc[0]["value"] == pytest.approx(1500.0)


def test_compute_holdings_empty_prices():
    from src.portfolio import compute_holdings

    result = compute_holdings(pd.DataFrame(columns=["ticker", "close", "time"]), {"AAPL": 10})
    assert result.empty


def test_compute_equity_curve_no_active_tickers():
    from src.portfolio import compute_equity_curve

    engine = MagicMock()
    result = compute_equity_curve(engine, {"KHC": 0, "NOC": 0})
    assert list(result.columns) == ["time", "portfolio_value"]
    assert result.empty
