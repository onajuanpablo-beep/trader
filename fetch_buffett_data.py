"""
Fetches fundamental financial data for all TICKERS from yfinance and writes
the JSON file that buffett_score.py expects at tempfile.gettempdir()/buffett_raw.json
"""
import json, tempfile, os
import yfinance as yf
import pandas as pd
from src.config import TICKERS


def _series(df, *row_names):
    """Return the first matching row from a financial statement as a list (most-recent first)."""
    for name in row_names:
        for col in df.index:
            if name.lower() in str(col).lower():
                row = df.loc[col].dropna()
                return [float(v) for v in row.values]
    return []


def fetch_ticker(tk):
    t = yf.Ticker(tk)
    info = t.info or {}

    # ── Scalar fields ──────────────────────────────────────────────
    price      = info.get("currentPrice") or info.get("regularMarketPrice") or 0
    mktcap     = info.get("marketCap") or 0
    beta       = info.get("beta") or 1.0
    shares     = info.get("sharesOutstanding") or 0
    ev         = info.get("enterpriseValue") or 0
    fcf        = info.get("freeCashflow") or 0
    payout     = info.get("payoutRatio") or 0
    roe        = info.get("returnOnEquity") or 0
    net_margin = info.get("profitMargins") or 0
    op_margin  = info.get("operatingMargins") or 0
    gm         = info.get("grossMargins") or 0
    insider    = info.get("heldPercentInsiders") or 0
    debt       = info.get("totalDebt") or 0
    cash       = info.get("totalCash") or 0
    peg        = info.get("pegRatio")
    pe         = info.get("trailingPE")
    sector     = info.get("sector", "")
    industry   = info.get("industry", "")
    eg         = info.get("earningsGrowth") or 0
    bvps       = info.get("bookValue") or 0

    # ── Currency mismatch detection ────────────────────────────────────
    # ADRs (e.g. TSM) report financials in their home currency (TWD) but
    # price/shares come back in USD. Mixing the two produces nonsense
    # owner-earnings, IV, and P/B numbers. Flag it so the scorer can
    # suppress T11/T12.
    fin_ccy   = info.get("financialCurrency")
    price_ccy = info.get("currency")
    currency_mismatch = bool(fin_ccy and price_ccy and fin_ccy != price_ccy)

    # ── Price 5 years ago ──────────────────────────────────────────
    hist5 = t.history(period="5y", interval="1mo")
    price_5yr_ago = float(hist5["Close"].iloc[0]) if not hist5.empty else None

    # ── Financial statements (annual, most-recent first) ──────────
    inc  = t.income_stmt   if hasattr(t, "income_stmt")   else t.financials
    bal  = t.balance_sheet
    cf   = t.cashflow

    inc  = inc  if inc  is not None and not inc.empty  else pd.DataFrame()
    bal  = bal  if bal  is not None and not bal.empty  else pd.DataFrame()
    cf   = cf   if cf   is not None and not cf.empty   else pd.DataFrame()

    # income statement series
    rev_s   = _series(inc, "Total Revenue")
    ni_s    = _series(inc, "Net Income")
    gp_s    = _series(inc, "Gross Profit")
    oi_s    = _series(inc, "Operating Income", "Operating Revenue")
    ebit_s  = _series(inc, "EBIT", "Earnings Before Interest")
    da_s    = _series(cf,  "Depreciation", "D&A", "Depreciation And Amortization")
    pretax_s = _series(inc, "Pretax Income", "Income Before Tax")
    tax_s   = _series(inc, "Tax Provision", "Income Tax")
    int_s   = _series(inc, "Interest Expense")

    # cash flow series
    capex_s  = _series(cf, "Capital Expenditure", "Capital Expenditures")
    divs_s   = _series(cf, "Cash Dividends Paid", "Common Stock Dividend", "Dividends Paid")
    bbs_s    = _series(cf, "Repurchase Of Capital Stock", "Common Stock Repurchase",
                           "Purchase Of Business", "Repurchase of Common Stock")
    wc_s     = _series(cf, "Change In Working Capital", "Changes In Working Capital")

    # balance sheet series
    eq_s     = _series(bal, "Stockholders Equity", "Total Equity", "Common Stock Equity")
    assets_s = _series(bal, "Total Assets")
    gw_s     = _series(bal, "Goodwill")
    td_s     = _series(bal, "Total Debt", "Long Term Debt")
    re_s     = _series(bal, "Retained Earnings")
    cash_s   = _series(bal, "Cash And Cash Equivalents", "Cash Cash Equivalents")
    sh_s     = _series(bal, "Share Issued", "Common Stock", "Ordinary Shares Number")

    # fallback shares from info
    if not sh_s and shares:
        sh_s = [shares]

    return {
        "price": price, "market_cap": mktcap, "beta": beta, "shares": shares,
        "ev": ev, "fcf": fcf, "payout_ratio": payout, "roe": roe,
        "net_margin": net_margin, "operating_margin": op_margin, "gross_margin": gm,
        "insider_pct": insider, "debt_total": debt, "cash": cash,
        "peg": peg, "pe_trailing": pe, "sector": sector, "industry": industry,
        "earnings_growth": eg, "book_value_ps": bvps, "price_5yr_ago": price_5yr_ago,
        "currency": price_ccy, "financial_currency": fin_ccy,
        "currency_mismatch": currency_mismatch,
        "revenue_series": rev_s, "net_income_series": ni_s,
        "gross_profit_series": gp_s, "operating_income_series": oi_s,
        "ebit_series": ebit_s, "da_series": da_s,
        "capex_series": capex_s, "dividends_series": divs_s,
        "buybacks_series": bbs_s, "wc_change_series": wc_s,
        "equity_series": eq_s, "total_assets_series": assets_s,
        "goodwill_series": gw_s, "total_debt_series": td_s,
        "retained_earnings_series": re_s, "cash_series": cash_s,
        "shares_series": sh_s, "pretax_income_series": pretax_s,
        "tax_provision_series": tax_s, "interest_expense_series": int_s,
    }


if __name__ == "__main__":
    data = {}
    for tk in TICKERS:
        print(f"  fetching {tk}...", flush=True)
        try:
            data[tk] = fetch_ticker(tk)
        except Exception as e:
            print(f"  ERROR {tk}: {e}")

    out = os.path.join(tempfile.gettempdir(), "buffett_raw.json")
    with open(out, "w") as f:
        json.dump(data, f)
    print(f"\nSaved → {out}")
