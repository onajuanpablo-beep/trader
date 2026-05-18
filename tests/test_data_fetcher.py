import pandas as pd
import pytest
from unittest.mock import MagicMock, patch
from requests.exceptions import ConnectionError as RequestsConnectionError
from sqlalchemy.exc import SQLAlchemyError


def _yf_df(multi=False, ticker="AAPL"):
    """Build a yfinance-shaped DataFrame for one ticker."""
    df = pd.DataFrame(
        {
            "Open":   [100.0, 101.0],
            "High":   [102.0, 103.0],
            "Low":    [ 99.0, 100.0],
            "Close":  [101.0, 102.0],
            "Volume": [1000, 2000],
        },
        index=pd.DatetimeIndex(["2024-01-01", "2024-01-02"], name="Date"),
    )
    if multi:
        df.columns = pd.MultiIndex.from_product([df.columns, [ticker]])
    return df


def _executed_rows(engine):
    """Pull the rows list passed to conn.execute(text, rows) from the mock."""
    conn = engine.begin.return_value.__enter__.return_value
    return conn.execute.call_args.args[1]


def test_inserts_rows_and_returns_count():
    from src.data_fetcher import update_stock_data

    engine = MagicMock()
    with patch("src.data_fetcher.yf.download", return_value=_yf_df()):
        result = update_stock_data(engine, ["AAPL"])

    assert result == {"AAPL": 2}
    rows = _executed_rows(engine)
    assert len(rows) == 2
    assert {"time", "open", "high", "low", "close", "volume", "ticker"} <= rows[0].keys()
    assert all(r["ticker"] == "AAPL" for r in rows)
    assert rows[0]["close"] == 101.0


def test_flattens_multiindex_columns():
    from src.data_fetcher import update_stock_data

    engine = MagicMock()
    with patch("src.data_fetcher.yf.download", return_value=_yf_df(multi=True)):
        result = update_stock_data(engine, ["AAPL"])

    assert result == {"AAPL": 2}
    rows = _executed_rows(engine)
    # MultiIndex would have produced tuple keys like ('open', 'AAPL'); the
    # flatten step ensures plain lowercase keys make it into the row dicts.
    assert "close" in rows[0]
    assert ("close", "AAPL") not in rows[0]


def test_empty_dataframe_returns_zero():
    from src.data_fetcher import update_stock_data

    engine = MagicMock()
    with patch("src.data_fetcher.yf.download", return_value=pd.DataFrame()):
        result = update_stock_data(engine, ["AAPL"])

    assert result == {"AAPL": 0}
    engine.begin.assert_not_called()


def test_network_error_is_caught_per_ticker():
    from src.data_fetcher import update_stock_data

    engine = MagicMock()
    with patch("src.data_fetcher.yf.download", side_effect=RequestsConnectionError("boom")), \
         patch("src.data_fetcher.time.sleep"):
        result = update_stock_data(engine, ["AAPL"])

    assert result["AAPL"].startswith("ERROR fetch:")
    engine.begin.assert_not_called()


def test_db_error_is_caught_per_ticker():
    from src.data_fetcher import update_stock_data

    engine = MagicMock()
    engine.begin.return_value.__enter__.return_value.execute.side_effect = SQLAlchemyError("boom")
    with patch("src.data_fetcher.yf.download", return_value=_yf_df()):
        result = update_stock_data(engine, ["AAPL"])

    assert result["AAPL"].startswith("ERROR db:")


def test_unknown_exception_propagates():
    """Schema drift (e.g. yfinance renaming a column) should NOT be silently
    swallowed — that was the bug fixed by narrowing the except blocks."""
    from src.data_fetcher import update_stock_data

    bad_df = _yf_df()
    bad_df = bad_df.rename(columns={"Close": "ClosingPrice"})  # missing 'Close'
    engine = MagicMock()
    with patch("src.data_fetcher.yf.download", return_value=bad_df):
        with pytest.raises(KeyError):
            update_stock_data(engine, ["AAPL"])
