"""
Generates tests/fixtures/buffett_raw.json with two synthetic tickers:
  AAPL  — rich, ten years of series, hits the hardcoded ages/simple_biz path
  RKLB  — sparse, hits fallback paths (short series, missing fields, dilution)

Run: python tests/fixtures/build_fixture.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent

aapl = {
    "price": 230.0,
    "market_cap": 3_500_000_000_000,
    "beta": 1.25,
    "shares": 15_000_000_000,
    "ev": 3_580_000_000_000,
    "fcf": 110_000_000_000,
    "payout_ratio": 0.16,
    "roe": 1.50,
    "net_margin": 0.24,
    "operating_margin": 0.31,
    "gross_margin": 0.46,
    "insider_pct": 0.0007,
    "debt_total": 107_000_000_000,
    "cash": 30_000_000_000,
    "peg": 2.5,
    "pe_trailing": 37.0,
    "sector": "Technology",
    "industry": "Consumer Electronics",
    "earnings_growth": 0.08,
    "book_value_ps": 4.0,
    "price_5yr_ago": 90.0,
    "revenue_series":          [391e9, 383e9, 394e9, 366e9, 274e9, 260e9, 266e9, 229e9, 215e9, 234e9],
    "net_income_series":       [ 94e9,  97e9, 100e9,  95e9,  57e9,  55e9,  59e9,  48e9,  45e9,  53e9],
    "gross_profit_series":     [181e9, 169e9, 170e9, 152e9, 105e9, 98e9, 101e9, 88e9, 84e9, 93e9],
    "operating_income_series": [123e9, 114e9, 119e9, 108e9, 66e9, 64e9, 71e9, 61e9, 60e9, 71e9],
    "ebit_series":             [123e9, 114e9, 119e9, 108e9, 66e9, 64e9, 71e9, 61e9, 60e9, 71e9],
    "da_series":               [ 11e9,  11e9,  11e9,  11e9, 11e9, 12e9, 11e9, 10e9, 10e9, 11e9],
    "capex_series":            [ -9e9,  -11e9,  -11e9,  -11e9, -7e9, -10e9, -13e9, -12e9, -13e9, -11e9],
    "dividends_series":        [ -15e9, -15e9, -14e9, -14e9, -14e9, -14e9, -13e9, -12e9, -12e9, -11e9],
    "buybacks_series":         [-95e9, -90e9, -89e9, -86e9, -72e9, -67e9, -75e9, -33e9, -29e9, -36e9],
    "wc_change_series":        [  3e9,   2e9,  -8e9,  -5e9,  -2e9,  4e9, -3e9, 1e9, -2e9, 0],
    "equity_series":           [ 57e9,  62e9,  51e9,  63e9,  65e9,  90e9, 107e9, 134e9, 128e9, 119e9],
    "total_assets_series":     [364e9, 353e9, 352e9, 351e9, 324e9, 339e9, 366e9, 376e9, 322e9, 290e9],
    "goodwill_series":         [   0,    0,    0,    0,    0,    0,    0,    0,    0,    0],
    "total_debt_series":       [107e9, 111e9, 120e9, 124e9, 112e9, 108e9, 115e9, 116e9,  87e9,  64e9],
    "retained_earnings_series":[-20e9,  -3e9,  6e9, 14e9, 45e9, 70e9, 99e9, 99e9, 92e9, 87e9],
    "cash_series":             [ 30e9,  29e9,  24e9,  35e9, 39e9, 49e9, 26e9, 21e9, 22e9, 14e9],
    "shares_series":           [15.0e9, 15.4e9, 15.8e9, 16.4e9, 16.8e9, 17.5e9, 18.6e9, 19.8e9, 21.0e9, 22.0e9],
    "pretax_income_series":    [113e9, 114e9, 119e9, 109e9, 67e9, 67e9, 73e9, 64e9, 61e9, 72e9],
    "tax_provision_series":    [ 19e9,  17e9,  19e9,  14e9, 10e9, 12e9, 14e9, 16e9, 16e9, 19e9],
    "interest_expense_series": [  4e9,   3e9,   3e9,   3e9,  3e9,  3e9,  3e9,  3e9,  2e9,  1e9],
}

rklb = {
    "price": 25.0,
    "market_cap": 12_000_000_000,
    "beta": 2.10,
    "shares": 480_000_000,
    "ev": 11_500_000_000,
    "fcf": -120_000_000,
    "payout_ratio": 0,
    "roe": -0.40,
    "net_margin": -0.40,
    "operating_margin": -0.35,
    "gross_margin": 0.25,
    "insider_pct": 0.10,
    "debt_total": 350_000_000,
    "cash": 500_000_000,
    "peg": None,
    "pe_trailing": None,
    "sector": "Industrials",
    "industry": "Aerospace & Defense",
    "earnings_growth": -0.20,
    "book_value_ps": 1.50,
    "price_5yr_ago": 10.0,
    "revenue_series":          [450e6, 245e6, 211e6, 62e6],
    "net_income_series":       [-180e6, -183e6, -135e6, -117e6],
    "gross_profit_series":     [110e6,  53e6,  20e6,  15e6],
    "operating_income_series": [-160e6, -150e6, -120e6, -100e6],
    "ebit_series":             [-160e6, -150e6, -120e6, -100e6],
    "da_series":               [  35e6,  30e6,  25e6,  10e6],
    "capex_series":            [ -55e6, -50e6, -25e6, -15e6],
    "dividends_series":        [],
    "buybacks_series":         [],
    "wc_change_series":        [ -20e6, -10e6, -5e6, 0],
    "equity_series":           [ 700e6, 600e6, 550e6, 450e6],
    "total_assets_series":     [1500e6, 1100e6, 900e6, 700e6],
    "goodwill_series":         [  60e6,  60e6,  60e6,  0],
    "total_debt_series":       [ 350e6, 350e6, 100e6,  50e6],
    "retained_earnings_series":[-900e6, -720e6, -540e6, -400e6],
    "cash_series":             [ 500e6, 400e6, 250e6, 200e6],
    "shares_series":           [480e6, 470e6, 460e6, 290e6],
    "pretax_income_series":    [-180e6, -183e6, -135e6, -117e6],
    "tax_provision_series":    [    0,     0,     0,     0],
    "interest_expense_series": [ 25e6,  20e6,  10e6,   5e6],
}

data = {"AAPL": aapl, "RKLB": rklb}

out = HERE / "buffett_raw.json"
out.write_text(json.dumps(data, indent=2))
print(f"wrote {out}")
