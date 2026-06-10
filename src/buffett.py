"""
Warren Buffett 12-tenet scorecard.

Pure-function port of the original buffett_score.py monolith. Each tenet is
its own function returning (score, note). Cross-tenet shared computations
(ROIC/WACC, owner earnings, DCF intrinsic value) are factored out into
their own helpers so each tenet stays testable.
"""
import os
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ── Market assumptions ─────────────────────────────────────────────────────
# These feed every WACC and DCF, so a stale value silently distorts T3, T4,
# T8, T11, T12. Override via env at runtime; bump the defaults when they
# drift far from current. Defaults last reviewed 2026-04.

RF = float(os.getenv("BUFFETT_RF", "0.043"))    # 10y Treasury yield
ERP = float(os.getenv("BUFFETT_ERP", "0.055"))  # Equity risk premium

WEIGHTS: Dict[str, float] = {
    'T1': 0.05, 'T2': 0.08, 'T3': 0.10, 'T4': 0.07, 'T5': 0.03, 'T6': 0.03,
    'T7': 0.10, 'T8': 0.10, 'T9': 0.10, 'T10': 0.08, 'T11': 0.13, 'T12': 0.13,
}

TENET_NAMES: Dict[str, str] = {
    'T1': 'Business Simplicity', 'T2': 'Consistent Oper. History',
    'T3': 'Long-term Prospects/Moat', 'T4': 'Capital Allocation',
    'T5': 'Management Candor', 'T6': 'Resist Inst. Imperative',
    'T7': 'Return on Equity', 'T8': 'Owner Earnings',
    'T9': 'Profit Margins', 'T10': 'Retained Earnings Value',
    'T11': 'Intrinsic Value (DCF)', 'T12': 'Margin of Safety',
}

@dataclass(frozen=True)
class BusinessProfile:
    """T1 simplicity inputs. `core` is mutually exclusive across all tickers
    ('simple', 'moderate', or 'complex'). `has_side_bets` is an orthogonal
    flag: True when the business runs notable secondary ventures beyond
    what its `core` tier suggests (Google's "other bets", Amazon's many
    adjacent businesses). It suppresses the +1 "cleanliness" bonus.
    Tickers absent from BUSINESS_PROFILES default to core='complex',
    has_side_bets=False.
    """
    core: str = 'complex'  # one of 'simple', 'moderate', 'complex'
    has_side_bets: bool = False


BUSINESS_PROFILES: Dict[str, BusinessProfile] = {
    'AAPL':  BusinessProfile('simple'),
    'MSFT':  BusinessProfile('simple'),
    'V':     BusinessProfile('simple'),
    'JPM':   BusinessProfile('simple'),
    'NOC':   BusinessProfile('simple'),
    'KHC':   BusinessProfile('simple'),
    'NVDA':  BusinessProfile('simple'),
    'META':  BusinessProfile('moderate'),
    'UNH':   BusinessProfile('moderate'),
    'GOOGL': BusinessProfile('complex',  has_side_bets=True),
    'AMZN':  BusinessProfile('complex',  has_side_bets=True),
}

_CORE_BASE_SCORE = {'simple': 4, 'moderate': 3, 'complex': 2}

COMPANY_AGES: Dict[str, int] = {
    'AAPL': 48, 'MSFT': 49, 'GOOGL': 26, 'AMZN': 30, 'META': 20, 'TSLA': 21,
    'JPM': 25, 'V': 66, 'UNH': 46, 'KHC': 150, 'NOC': 100, 'NVDA': 31,
}
DEFAULT_AGE = 20


# ── Helpers ────────────────────────────────────────────────────────────────

def cagr(end, start, years):
    if not end or not start or start <= 0 or end <= 0:
        return None
    return (end / start) ** (1 / years) - 1


def slope(series):
    n = len(series)
    if n < 2:
        return 0
    xs = list(range(n))
    mx = sum(xs) / n
    my = sum(series) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, series))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den if den else 0


def pct(v):
    return f"{v*100:.1f}%" if v is not None else "N/A"


def fmt(v, d=2):
    return f"{v:,.{d}f}" if v is not None else "N/A"


def rating(score):
    if score >= 80:
        return "STAR5 Exceptional"
    if score >= 65:
        return "STAR4 Strong"
    if score >= 50:
        return "STAR3 Good"
    if score >= 35:
        return "STAR2 Fair"
    return "STAR1 Weak"


# ── Shared cross-tenet computations ────────────────────────────────────────

@dataclass
class RoicResult:
    roic: Optional[float] = None
    wacc: float = 0.0
    spread: Optional[float] = None  # roic - wacc


@dataclass
class OwnerEarningsResult:
    oe: Optional[float] = None
    oe_ps: Optional[float] = None
    oe_cagr: Optional[float] = None
    oe_yield: Optional[float] = None
    fcf_conv: Optional[float] = None


@dataclass
class IntrinsicValueResult:
    iv_ps: Optional[float] = None
    iv_cons: Optional[float] = None
    mos: Optional[float] = None
    g1: Optional[float] = None
    r_dcf: Optional[float] = None
    oe_base: Optional[float] = None
    currency_mismatch: bool = False


def compute_roic(d) -> RoicResult:
    """ROIC, WACC, and their spread. Returns wacc=RF+beta*ERP fallback if data is sparse."""
    beta = d.get('beta') or 1.0
    debt = d.get('debt_total') or 0
    mktcap = d.get('market_cap') or 0
    ebit_s = d['ebit_series']
    td = d['total_debt_series']
    eq = d['equity_series']
    cash_s = d['cash_series']

    out = RoicResult(wacc=RF + beta * ERP)
    if not (ebit_s and td and eq and cash_s):
        return out

    ebit_v = ebit_s[0]
    tax_rate = 0.21
    if d['pretax_income_series'] and d['tax_provision_series'] and d['pretax_income_series'][0]:
        tax_rate = max(0.10, min(0.35, d['tax_provision_series'][0] / d['pretax_income_series'][0]))

    ic = (td[0] if td else 0) + (eq[0] if eq else 0) - (cash_s[0] if cash_s else 0)
    out.roic = ebit_v * (1 - tax_rate) / ic if ic > 0 else None

    int_exp = abs(d['interest_expense_series'][0]) if d['interest_expense_series'] else (debt * 0.04)
    rd = int_exp / debt if debt else 0.04
    e_ratio = mktcap / (mktcap + debt) if (mktcap + debt) else 0.8
    d_ratio = 1 - e_ratio
    re_cost = RF + beta * ERP
    out.wacc = e_ratio * re_cost + d_ratio * rd * (1 - tax_rate)
    out.spread = (out.roic - out.wacc) if out.roic else None
    return out


def compute_owner_earnings(d) -> OwnerEarningsResult:
    """Owner earnings (Buffett's preferred FCF measure) plus 5y CAGR and yields."""
    ni = d['net_income_series']
    da = d['da_series']
    capex_raw = d['capex_series']
    capex = [abs(x) for x in capex_raw]
    wc = d['wc_change_series']
    shares = d.get('shares') or 0
    ev = d.get('ev') or 0
    fcf = d.get('fcf') or 0

    out = OwnerEarningsResult()
    if not (ni and da and capex and len(ni) >= 1 and len(da) >= 1 and len(capex) >= 1):
        return out

    ni_v = ni[0]
    da_v = da[0]
    cap_v = capex[0]
    # wc only enters the OE figure when we have a like-for-like 5y endpoint
    # for the CAGR comparison too; otherwise omit both ends so the CAGR
    # isn't biased by an asymmetric working-capital subtraction.
    have_wc5 = bool(wc) and len(wc) >= 5
    wc_v = wc[0] if have_wc5 else 0
    maint_capex = min(da_v, cap_v * 0.65)
    out.oe = ni_v + da_v - maint_capex - wc_v
    out.oe_yield = out.oe / ev if ev and ev > 0 else None
    out.fcf_conv = fcf / ni_v if fcf and ni_v and ni_v > 0 else None

    if len(ni) >= 5 and len(da) >= 5 and len(capex) >= 5:
        ni5 = ni[4]
        da5 = da[4]
        cap5 = capex[4]
        maint5 = min(da5, cap5 * 0.65)
        wc5 = wc[4] if have_wc5 else 0
        oe5 = ni5 + da5 - maint5 - wc5
        out.oe_cagr = cagr(out.oe, oe5, 5) if oe5 > 0 else None

    out.oe_ps = out.oe / shares if shares else None
    return out


def compute_intrinsic_value(d, oe_res: OwnerEarningsResult) -> IntrinsicValueResult:
    """Two-stage DCF using owner earnings (or FCF as fallback)."""
    out = IntrinsicValueResult()
    if d.get('currency_mismatch'):
        out.currency_mismatch = True
        return out

    shares = d.get('shares') or 0
    price = d.get('price') or 0
    beta = d.get('beta') or 1.0
    fcf = d.get('fcf') or 0

    oe_base = oe_res.oe if oe_res.oe and oe_res.oe > 0 else (fcf if fcf and fcf > 0 else None)
    out.oe_base = oe_base
    if not (oe_base and shares and shares > 0):
        return out

    oe_cagr_v = oe_res.oe_cagr if oe_res.oe_cagr else 0.07
    eg_v = d.get('earnings_growth') or 0.07
    g1_raw = oe_cagr_v * 0.75 if oe_cagr_v else eg_v * 0.75
    g1 = max(0.03, min(0.20, g1_raw))
    g2 = 0.03
    r_dcf = max(0.09, min(0.14, RF + beta * ERP))
    pv1 = sum(oe_base * (1 + g1) ** t / (1 + r_dcf) ** t for t in range(1, 11))
    oe_yr10 = oe_base * (1 + g1) ** 10
    tv = oe_yr10 * (1 + g2) / (r_dcf - g2)
    pv2 = tv / (1 + r_dcf) ** 10
    iv_total = pv1 + pv2
    out.iv_ps = iv_total / shares
    out.iv_cons = out.iv_ps * 0.75
    out.mos = (out.iv_cons - price) / out.iv_cons if out.iv_cons else None
    out.g1 = g1
    out.r_dcf = r_dcf
    return out


# ── Tenets (each returns (score, note)) ────────────────────────────────────

def tenet_t1_simplicity(ticker: str, d) -> Tuple[int, str]:
    profile = BUSINESS_PROFILES.get(ticker, BusinessProfile())
    age = COMPANY_AGES.get(ticker, DEFAULT_AGE)
    t1 = _CORE_BASE_SCORE[profile.core] + 3
    if age >= 10:
        t1 += 2
    if not profile.has_side_bets:
        t1 += 1
    note = f"sector={d.get('sector', '')}, age~{age}yr"
    return min(10, t1), note


def tenet_t2_history(d) -> Tuple[int, str]:
    ni = d['net_income_series']
    if len(ni) < 5:
        return 5, "Insufficient NI history"

    t2 = 0
    ni_now = ni[0]
    ni_5 = ni[min(4, len(ni) - 1)]
    eps_cagr5 = cagr(ni_now, ni_5, 5)
    eps_cagr10 = cagr(ni[0], ni[min(9, len(ni) - 1)], min(10, len(ni) - 1)) if len(ni) >= 8 else eps_cagr5
    pos_years = sum(1 for x in ni[:10] if x > 0)
    tot_years = min(10, len(ni))
    mean_ni = statistics.mean(ni[:10])
    cv = (statistics.stdev(ni[:10]) / abs(mean_ni)) if len(ni) >= 3 and mean_ni != 0 else None

    if eps_cagr10 and eps_cagr10 > 0.08:
        t2 += 3
    if eps_cagr5 and eps_cagr5 > 0.05:
        t2 += 2
    if cv is not None:
        if cv < 0.20:
            t2 += 2
        elif cv < 0.40:
            t2 += 1
    if pos_years == tot_years:
        t2 += 3
    elif pos_years / tot_years >= 0.8:
        t2 += 1

    note = (
        f"EPS_CAGR5={pct(eps_cagr5)}, EPS_CAGR10={pct(eps_cagr10)}, "
        f"CV={fmt(cv,2) if cv else 'N/A'}, pos_yrs={pos_years}/{tot_years}"
    )
    return min(10, t2), note


def tenet_t3_moat(d, roic: RoicResult) -> Tuple[int, str]:
    if d.get('currency_mismatch'):
        fc = d.get('financial_currency') or '?'
        pc = d.get('currency') or '?'
        return 5, (
            f"Skipped: ROIC/WACC spread mixes {fc} debt with {pc} market cap"
        )

    rev = d['revenue_series']
    gp = d['gross_profit_series']
    roe_ttm = d.get('roe') or 0
    payout = d.get('payout_ratio') or 0

    t3 = 0
    if roic.roic is not None:
        note = f"ROIC={pct(roic.roic)}, WACC={pct(roic.wacc)}, Spread={pct(roic.spread)}"
    else:
        note = f"ROIC=N/A, WACC={pct(roic.wacc)}"

    if roic.spread is not None:
        if roic.spread > 0.10:
            t3 += 4
        elif roic.spread > 0.05:
            t3 += 3
        elif roic.spread > 0:
            t3 += 1

    if rev and gp and len(rev) >= 4 and len(gp) >= 4:
        gm_series = [gp[i] / rev[i] for i in range(min(5, len(rev), len(gp))) if rev[i]]
        gm_slope = slope(list(reversed(gm_series)))
        if gm_slope > 0:
            t3 += 3
        elif abs(gm_slope) < 0.005:
            t3 += 2
        note += f", GM_slope={gm_slope*100:.2f}%/yr"
    else:
        t3 += 2

    sg = roe_ttm * (1 - payout)
    if sg > 0.10:
        t3 += 2
    elif sg > 0.05:
        t3 += 1
    note += f", SustGrowth={pct(sg)}"
    return min(10, t3), note


def tenet_t4_capital_allocation(d, roic: RoicResult) -> Tuple[int, str]:
    if d.get('currency_mismatch'):
        fc = d.get('financial_currency') or '?'
        pc = d.get('currency') or '?'
        return 5, (
            f"Skipped: shareholder yield and P/B mix {fc} financials with {pc} price"
        )

    divs = d['dividends_series']
    bbs = d['buybacks_series']
    gw = d['goodwill_series']
    assets = d['total_assets_series']
    mktcap = d.get('market_cap') or 0
    price = d.get('price') or 0
    bv_ps_raw = d.get('book_value_ps')

    div_ttm = abs(divs[0]) if divs else 0
    bb_ttm = abs(bbs[0]) if bbs else 0
    sh_yield = (div_ttm + bb_ttm) / mktcap if mktcap else 0

    t4 = 0
    if sh_yield > 0.05:
        t4 += 3
    elif sh_yield > 0.02:
        t4 += 2

    gw_v = gw[0] if gw else 0
    asset_v = assets[0] if assets else 0
    gw_ratio = gw_v / asset_v if asset_v else 0
    if gw_ratio < 0.20:
        t4 += 2

    if roic.spread and roic.spread > 0:
        t4 += 3
    elif roic.spread and roic.spread > -0.02:
        t4 += 1

    pb = price / bv_ps_raw if bv_ps_raw and bv_ps_raw > 0 else None
    if pb and pb < 3:
        t4 += 2
    elif bb_ttm > 0:
        t4 += 1

    note = (
        f"SH_yield={pct(sh_yield)}, GW_ratio={pct(gw_ratio)}, "
        f"P/B={fmt(pb,1) if pb else 'N/A'}"
    )
    return min(10, t4), note


def tenet_t5_management_candor(d) -> Tuple[int, str]:
    insider_pct = d.get('insider_pct') or 0
    eg = d.get('earnings_growth') or 0
    payout = d.get('payout_ratio') or 0
    divs = d['dividends_series']
    div_ttm = abs(divs[0]) if divs else 0

    t5 = 0
    if insider_pct > 0.05:
        t5 += 3
    elif insider_pct > 0.01:
        t5 += 2
    if eg > 0:
        t5 += 2
    if div_ttm > 0 and payout < 0.8:
        t5 += 2
    elif div_ttm == 0:
        t5 += 1

    note = f"Insider={pct(insider_pct)}, EPS_growth={pct(eg)}, payout={pct(payout)}"
    return min(10, t5), note


def tenet_t6_resist_imperative(d) -> Tuple[int, str]:
    sh_s = d['shares_series']
    bbs = d['buybacks_series']
    gw = d['goodwill_series']
    ni = d['net_income_series']
    rev = d['revenue_series']
    capex_raw = d['capex_series']
    capex = [abs(x) for x in capex_raw]
    bb_ttm = abs(bbs[0]) if bbs else 0

    t6 = 0
    if sh_s and len(sh_s) >= 4:
        sh_now = sh_s[0]
        sh_5 = sh_s[min(4, len(sh_s) - 1)]
        dil = (sh_now - sh_5) / sh_5 if sh_5 else 0
        if dil < 0:
            t6 += 4
        elif dil < 0.05:
            t6 += 2
        note = f"Share_dilution={pct(dil)}"
    else:
        if bb_ttm > 0:
            t6 += 3
        note = "No share series, buybacks proxy"

    gw_now = gw[0] if gw else 0
    gw_5 = gw[min(4, len(gw) - 1)] if gw and len(gw) >= 4 else gw_now
    gw_change = gw_now - gw_5
    ni_cum5 = sum(x for x in ni[:5] if x > 0) if ni else 0
    acq_intensity = gw_change / ni_cum5 if ni_cum5 > 0 and gw_change > 0 else 0
    if acq_intensity < 0.10:
        t6 += 3
    elif acq_intensity < 0.25:
        t6 += 2

    if rev and len(rev) >= 4 and capex and len(capex) >= 4:
        rev_g = cagr(rev[0], rev[min(4, len(rev) - 1)], 4)
        cap_v5 = capex[min(4, len(capex) - 1)]
        cap_g = cagr(capex[0], cap_v5, 4) if cap_v5 and cap_v5 > 0 else None
        ce = rev_g / cap_g if cap_g and cap_g > 0 and rev_g else None
        if ce and ce > 1.5:
            t6 += 3
        note += f", AcqInt={fmt(acq_intensity,2)}, CapExEff={fmt(ce,1) if ce else 'N/A'}"
    return min(10, t6), note


def tenet_t7_roe(d) -> Tuple[int, str]:
    rev = d['revenue_series']
    ni = d['net_income_series']
    eq = d['equity_series']
    assets = d['total_assets_series']
    roe_ttm = d.get('roe') or 0

    if not (rev and ni and eq and assets and len(rev) >= 1 and len(ni) >= 1):
        return 5, "Insufficient data"

    roe_series = []
    for i in range(min(5, len(ni), len(eq), len(rev))):
        if rev[i] and eq[i] and eq[i] > 0:
            npm_i = ni[i] / rev[i]
            at_i = rev[i] / (assets[i] if i < len(assets) and assets[i] else rev[i])
            em_i = (assets[i] if i < len(assets) and assets[i] else rev[i]) / eq[i]
            roe_series.append(npm_i * at_i * em_i)
    roe_5yr_avg = statistics.mean(roe_series) if roe_series else roe_ttm
    roe_trend = slope(list(reversed(roe_series)))

    npm0 = ni[0] / rev[0] if rev[0] else 0
    avg_assets = (assets[0] + assets[1]) / 2 if len(assets) >= 2 else assets[0]
    at0 = rev[0] / avg_assets if avg_assets else 0
    avg_eq = (eq[0] + eq[1]) / 2 if len(eq) >= 2 else eq[0]
    em0 = avg_assets / avg_eq if avg_eq and avg_eq > 0 else None
    lev_distort = (em0 > 3.0 and roe_5yr_avg > 0.20) if em0 else False

    t7 = 0
    quality_roe = not lev_distort
    if roe_5yr_avg > 0.20 and quality_roe:
        t7 += 4
    elif roe_5yr_avg > 0.15:
        t7 += 3
    elif roe_5yr_avg > 0.10:
        t7 += 2
    if roe_trend > 0:
        t7 += 2
    if not lev_distort:
        t7 += 2
    else:
        t7 -= 2
    if all(r > 0.15 for r in roe_series):
        t7 += 2

    note = (
        f"ROE_5yr={pct(roe_5yr_avg)}, LevDist={lev_distort}, "
        f"NPM={pct(npm0)}, AT={fmt(at0,2)}, EM={fmt(em0,1) if em0 else 'N/A'}"
    )
    return max(0, min(10, t7)), note


def tenet_t8_owner_earnings(d, oe: OwnerEarningsResult) -> Tuple[int, str]:
    if d.get('currency_mismatch'):
        fc = d.get('financial_currency') or '?'
        pc = d.get('currency') or '?'
        return 5, (
            f"Skipped: OE yield mixes {fc} owner earnings with {pc} enterprise value"
        )

    ni = d['net_income_series']
    da = d['da_series']
    capex = [abs(x) for x in d['capex_series']]
    sh_s = d['shares_series']

    if not (ni and da and capex and len(ni) >= 1 and len(da) >= 1 and len(capex) >= 1):
        return 5, "Insufficient data"

    t8 = 0
    if oe.oe_yield:
        if oe.oe_yield > 0.06:
            t8 += 4
        elif oe.oe_yield > 0.04:
            t8 += 3
        elif oe.oe_yield > 0.02:
            t8 += 1
    if oe.fcf_conv:
        if oe.fcf_conv > 0.90:
            t8 += 2
        elif oe.fcf_conv > 0.80:
            t8 += 1
    if oe.oe_cagr:
        if oe.oe_cagr > 0.10:
            t8 += 2
        elif oe.oe_cagr > 0.05:
            t8 += 1
    if oe.oe_cagr and sh_s and len(sh_s) >= 4:
        sh5_v = sh_s[min(4, len(sh_s) - 1)]
        share_cagr = cagr(sh_s[0], sh5_v, 4)
        if share_cagr and share_cagr < 0:
            t8 += 2

    note = (
        f"OE={fmt(oe.oe/1e9,2)}B, OE_yield={pct(oe.oe_yield)}, "
        f"FCF_conv={fmt(oe.fcf_conv,2) if oe.fcf_conv else 'N/A'}, "
        f"OE_CAGR5={pct(oe.oe_cagr)}"
    )
    return min(10, t8), note


def tenet_t9_margins(d) -> Tuple[int, str]:
    net_margin = d.get('net_margin') or 0
    op_margin = d.get('operating_margin') or 0
    rev = d['revenue_series']
    gp = d['gross_profit_series']
    ni = d['net_income_series']
    oi = d['operating_income_series']

    t9 = 0
    if net_margin > 0.20:
        t9 += 3
    elif net_margin > 0.10:
        t9 += 2
    elif net_margin > 0.05:
        t9 += 1
    if op_margin > 0.25:
        t9 += 3
    elif op_margin > 0.15:
        t9 += 2

    if rev and gp and ni and oi and len(rev) >= 4:
        gm_s = [gp[i] / rev[i] for i in range(min(5, len(gp), len(rev))) if rev[i]]
        om_s = [oi[i] / rev[i] for i in range(min(5, len(oi), len(rev))) if rev[i]]
        nm_s = [ni[i] / rev[i] for i in range(min(5, len(ni), len(rev))) if rev[i]]
        gm_t = slope(list(reversed(gm_s))) if gm_s else 0
        om_t = slope(list(reversed(om_s))) if om_s else 0
        nm_t = slope(list(reversed(nm_s))) if nm_s else 0
        pos_trends = sum(1 for x in [gm_t, om_t, nm_t] if x > 0)
        if pos_trends == 3:
            t9 += 2
        elif pos_trends >= 2:
            t9 += 1
        if om_t > 0:
            t9 += 2
        note = (
            f"NM={pct(net_margin)}, OM={pct(op_margin)}, "
            f"GM_trend={gm_t*100:.2f}%, OM_trend={om_t*100:.2f}%, NM_trend={nm_t*100:.2f}%"
        )
    else:
        note = f"NM={pct(net_margin)}, OM={pct(op_margin)}"
    return min(10, t9), note


def tenet_t10_retained_earnings(d) -> Tuple[int, str]:
    re = d['retained_earnings_series']
    eq = d['equity_series']
    sh_s = d['shares_series']
    mktcap = d.get('market_cap') or 0
    shares = d.get('shares') or 0

    if not (re and len(re) >= 4 and mktcap):
        return 5, "Insufficient data"

    t10 = 0
    re_now = re[0]
    re_5 = re[min(4, len(re) - 1)]
    retained_accum = re_now - re_5
    price_5 = d.get('price_5yr_ago')
    mktcap_5 = price_5 * shares if price_5 and shares else None
    mktcap_change = mktcap - mktcap_5 if mktcap_5 else None
    vcr = mktcap_change / retained_accum if mktcap_change and retained_accum and retained_accum > 0 else None
    if vcr:
        if vcr > 2.0:
            t10 += 4
        elif vcr > 1.0:
            t10 += 3
        elif vcr > 0.5:
            t10 += 1

    if eq and len(eq) >= 4 and sh_s and len(sh_s) >= 4 and sh_s[0] and sh_s[min(4, len(sh_s) - 1)]:
        bv_now_calc = eq[0] / sh_s[0]
        bv_5_calc = eq[min(4, len(eq) - 1)] / sh_s[min(4, len(sh_s) - 1)]
        bv_cagr = cagr(bv_now_calc, bv_5_calc, 4) if bv_now_calc and bv_5_calc and bv_5_calc > 0 else None
        if bv_cagr and bv_cagr > 0.10:
            t10 += 3
        elif bv_cagr and bv_cagr > 0.05:
            t10 += 2
    else:
        bv_cagr = None

    pos_re_yrs = sum(1 for x in re[:5] if x > 0)
    if pos_re_yrs >= 4:
        t10 += 3

    note = (
        f"VCR={fmt(vcr,1) if vcr else 'N/A'}x, "
        f"BV_CAGR={pct(bv_cagr)}, RE_pos_yrs={pos_re_yrs}/5"
    )
    return min(10, t10), note


def tenet_t11_intrinsic_value(d, oe: OwnerEarningsResult, iv: IntrinsicValueResult) -> Tuple[int, str]:
    price = d.get('price') or 0

    if iv.currency_mismatch:
        fc = d.get('financial_currency') or '?'
        pc = d.get('currency') or '?'
        return 3, f"Skipped: financials in {fc} but price in {pc} (currency mismatch)"
    if not iv.iv_cons:
        return 3, "Cannot compute DCF (no owner earnings)"

    t11 = 0
    if iv.mos is not None:
        if price < iv.iv_cons * 0.50:
            t11 = 10
        elif price < iv.iv_cons * 0.75:
            t11 = 8
        elif price < iv.iv_cons * 1.00:
            t11 = 5
        elif price < iv.iv_cons * 1.25:
            t11 = 2

    note = (
        f"OE_base={fmt(iv.oe_base/1e9,2)}B, g1={pct(iv.g1)}, r={pct(iv.r_dcf)}, "
        f"IV_ps=${fmt(iv.iv_ps,0)}, IV_cons=${fmt(iv.iv_cons,0)}, "
        f"Price=${fmt(price,2)}, MOS={pct(iv.mos)}"
    )
    return min(10, t11), note


def tenet_t12_margin_of_safety(d, scores: Dict[str, int], iv: IntrinsicValueResult) -> Tuple[int, str]:
    if iv.currency_mismatch:
        return 2, "Skipped: currency mismatch (see T11)"
    if not (iv.iv_cons and iv.mos is not None):
        return 2, "IV not available"

    fcf = d.get('fcf') or 0
    ev = d.get('ev') or 0
    peg = d.get('peg')

    q_score = (scores['T3'] + scores['T7'] + scores['T9']) / 30
    req_mos = 0.40 - q_score * 0.20
    mos_excess = iv.mos - req_mos
    if mos_excess > 0.25:
        t12 = 10
    elif mos_excess > 0.10:
        t12 = 7
    elif mos_excess > 0:
        t12 = 4
    elif mos_excess > -0.10:
        t12 = 2
    else:
        t12 = 0

    if peg and peg < 1.0:
        t12 = min(10, t12 + 2)
    ev_fcf_ratio = ev / fcf if ev and fcf and fcf > 0 else None
    if ev_fcf_ratio and ev_fcf_ratio < 15:
        t12 = min(10, t12 + 2)

    note = (
        f"MOS={pct(iv.mos)}, ReqMOS={pct(req_mos)}, Excess={pct(mos_excess)}, "
        f"PEG={fmt(peg,1) if peg else 'N/A'}, "
        f"EV/FCF={fmt(ev_fcf_ratio,1) if ev_fcf_ratio else 'N/A'}"
    )
    return min(10, t12), note


# ── Top-level scoring ──────────────────────────────────────────────────────

@dataclass
class Scorecard:
    ticker: str
    scores: Dict[str, int] = field(default_factory=dict)
    notes: Dict[str, str] = field(default_factory=dict)
    weighted: float = 0.0
    rating: str = ""
    price: float = 0.0
    iv_cons: Optional[float] = None
    iv_ps: Optional[float] = None
    mos: Optional[float] = None
    oe_ps: Optional[float] = None
    oe_yield: Optional[float] = None
    roe_ttm: float = 0.0
    roic_spread: Optional[float] = None


def score_ticker(ticker: str, d) -> Scorecard:
    roic = compute_roic(d)
    oe = compute_owner_earnings(d)
    iv = compute_intrinsic_value(d, oe)

    sc: Dict[str, int] = {}
    notes: Dict[str, str] = {}
    sc['T1'], notes['T1'] = tenet_t1_simplicity(ticker, d)
    sc['T2'], notes['T2'] = tenet_t2_history(d)
    sc['T3'], notes['T3'] = tenet_t3_moat(d, roic)
    sc['T4'], notes['T4'] = tenet_t4_capital_allocation(d, roic)
    sc['T5'], notes['T5'] = tenet_t5_management_candor(d)
    sc['T6'], notes['T6'] = tenet_t6_resist_imperative(d)
    sc['T7'], notes['T7'] = tenet_t7_roe(d)
    sc['T8'], notes['T8'] = tenet_t8_owner_earnings(d, oe)
    sc['T9'], notes['T9'] = tenet_t9_margins(d)
    sc['T10'], notes['T10'] = tenet_t10_retained_earnings(d)
    sc['T11'], notes['T11'] = tenet_t11_intrinsic_value(d, oe, iv)
    sc['T12'], notes['T12'] = tenet_t12_margin_of_safety(d, sc, iv)

    weighted = sum(sc[k] * WEIGHTS[k] for k in WEIGHTS) * 10

    return Scorecard(
        ticker=ticker, scores=sc, notes=notes,
        weighted=weighted, rating=rating(weighted),
        price=d.get('price') or 0,
        iv_cons=iv.iv_cons, iv_ps=iv.iv_ps, mos=iv.mos,
        oe_ps=oe.oe_ps, oe_yield=oe.oe_yield,
        roe_ttm=d.get('roe') or 0, roic_spread=roic.spread,
    )


def score_all(data: Dict[str, dict]) -> Dict[str, Scorecard]:
    return {tk: score_ticker(tk, d) for tk, d in data.items()}


# ── Report formatting ──────────────────────────────────────────────────────

def format_summary_table(scorecards: Dict[str, Scorecard], date_str: str) -> str:
    lines: List[str] = []
    lines.append(f"BUFFETT PORTFOLIO SCORECARD  {date_str}")
    lines.append("-" * 105)
    header = (
        f"{'TICKER':<7} {'T1':>3} {'T2':>3} {'T3':>3} {'T4':>3} {'T5':>3} {'T6':>3} "
        f"{'T7':>3} {'T8':>3} {'T9':>3} {'T10':>3} {'T11':>3} {'T12':>3}  "
        f"{'SCORE':>6}  RATING"
    )
    lines.append(header)
    lines.append("-" * 105)

    sorted_tickers = sorted(scorecards.keys(), key=lambda x: -scorecards[x].weighted)
    for tk in sorted_tickers:
        s = scorecards[tk]
        sc2 = s.scores
        row = (
            f"{tk:<7} {sc2['T1']:>3} {sc2['T2']:>3} {sc2['T3']:>3} {sc2['T4']:>3} "
            f"{sc2['T5']:>3} {sc2['T6']:>3} {sc2['T7']:>3} {sc2['T8']:>3} {sc2['T9']:>3} "
            f"{sc2['T10']:>3} {sc2['T11']:>3} {sc2['T12']:>3}  "
            f"{s.weighted:>6.1f}  {s.rating}"
        )
        lines.append(row)
    lines.append("-" * 105)
    lines.append("")
    return "\n".join(lines)


def format_detailed_report(scorecards: Dict[str, Scorecard], date_str: str) -> str:
    lines: List[str] = []
    sorted_tickers = sorted(scorecards.keys(), key=lambda x: -scorecards[x].weighted)
    tenet_keys = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'T8', 'T9', 'T10', 'T11', 'T12']

    for tk in sorted_tickers:
        s = scorecards[tk]
        sc2 = s.scores
        nt = s.notes
        lines.append(f"\n{'=' * 70}")
        lines.append(f"  BUFFETT SCORECARD  {tk}  {date_str}")
        lines.append(f"{'=' * 70}")
        lines.append(f"  {'TENET':<32} {'RAW':>5}  {'WT':>5}  {'CONTRIB':>7}")
        lines.append("  " + "-" * 53)
        for tn in tenet_keys:
            contrib = sc2[tn] * WEIGHTS[tn] * 10
            lines.append(
                f"  {TENET_NAMES[tn]:<32} {sc2[tn]:>3}/10  {WEIGHTS[tn]*100:>4.0f}%  {contrib:>6.1f}"
            )
        lines.append("  " + "-" * 53)
        lines.append(f"  {'WEIGHTED TOTAL':<32}              {s.weighted:>6.1f} / 100")
        lines.append(f"  {'RATING':<32}              {s.rating}")
        lines.append("")
        lines.append("  KEY METRICS")
        if s.price:
            lines.append(f"    Current Price:          ${s.price:>8.2f}")
        if s.iv_cons:
            lines.append(f"    IV (Conservative):      ${s.iv_cons:>8.0f}")
        if s.mos is not None:
            lines.append(f"    Margin of Safety:       {pct(s.mos):>8}")
        lines.append(f"    ROE (TTM):              {pct(s.roe_ttm):>8}")
        if s.roic_spread is not None:
            lines.append(f"    ROIC Spread:            {pct(s.roic_spread):>8}")
        if s.oe_yield is not None:
            lines.append(f"    OE Yield:               {pct(s.oe_yield):>8}")
        lines.append("")
        lines.append("  NOTES PER TENET:")
        for tn in tenet_keys:
            lines.append(f"    {tn}: {nt.get(tn,'')}")
    return "\n".join(lines)
