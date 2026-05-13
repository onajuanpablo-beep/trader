from unittest.mock import MagicMock, patch

import pytest


# ── get_engine ─────────────────────────────────────────────────────────────

def test_get_engine_builds_postgresql_url():
    from src import database
    from src.config import DB_USER, DB_HOST, DB_PORT, DB_NAME

    database.get_engine.cache_clear()
    with patch("src.database.create_engine") as mock_create:
        database.get_engine()

    mock_create.assert_called_once()
    url = mock_create.call_args.args[0]
    assert url.startswith("postgresql+psycopg2://")
    assert DB_USER in url
    assert f"@{DB_HOST}:{DB_PORT}/{DB_NAME}" in url


def test_get_engine_returns_same_instance_on_repeat_calls():
    from src import database

    database.get_engine.cache_clear()
    with patch("src.database.create_engine", return_value=object()) as mock_create:
        first = database.get_engine()
        second = database.get_engine()

    assert first is second
    mock_create.assert_called_once()


# ── init_table ─────────────────────────────────────────────────────────────

def _executed_sql(conn):
    return [c.args[0].text for c in conn.execute.call_args_list]


def test_init_table_creates_table_and_hypertable_when_timescale_present():
    from src.database import init_table

    engine = MagicMock()
    conn = engine.begin.return_value.__enter__.return_value
    conn.execute.return_value.scalar.return_value = 1   # pg_extension says yes

    init_table(engine)

    sqls = _executed_sql(conn)
    assert len(sqls) == 4
    assert "CREATE TABLE IF NOT EXISTS stock_prices" in sqls[0]
    assert "stock_prices_ticker_time_idx" in sqls[1]
    assert "pg_extension" in sqls[2]
    assert "create_hypertable" in sqls[3]


def test_init_table_skips_hypertable_when_timescale_absent():
    from src.database import init_table

    engine = MagicMock()
    conn = engine.begin.return_value.__enter__.return_value
    conn.execute.return_value.scalar.return_value = None  # no extension row

    init_table(engine)

    sqls = _executed_sql(conn)
    assert len(sqls) == 3
    assert "CREATE TABLE" in sqls[0]
    assert "stock_prices_ticker_time_idx" in sqls[1]
    assert "pg_extension" in sqls[2]
    assert not any("create_hypertable" in s for s in sqls)


def test_init_table_propagates_create_hypertable_errors():
    """Regression guard: the previous bare-except silently swallowed any
    failure here (perms, version mismatch, etc). It must now propagate."""
    from src.database import init_table

    engine = MagicMock()
    conn = engine.begin.return_value.__enter__.return_value

    boom = RuntimeError("permission denied")

    def side_effect(stmt, *args, **kwargs):
        if "create_hypertable" in stmt.text:
            raise boom
        result = MagicMock()
        result.scalar.return_value = 1   # pretend TimescaleDB is installed
        return result

    conn.execute.side_effect = side_effect

    with pytest.raises(RuntimeError, match="permission denied"):
        init_table(engine)
