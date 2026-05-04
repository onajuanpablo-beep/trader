import json, math, statistics, os, tempfile, datetime

with open(os.path.join(tempfile.gettempdir(), 'buffett_raw.json')) as f:
    D = json.load(f)

TODAY = datetime.date.today().isoformat()

RF = 0.043
ERP = 0.055

def cagr(end, start, years):
    if not end or not start or start <= 0 or end <= 0: return None
    return (end/start)**(1/years) - 1

def slope(series):
    n = len(series)
    if n < 2: return 0
    xs = list(range(n))
    mx = sum(xs)/n; my = sum(series)/n
    num = sum((x-mx)*(y-my) for x,y in zip(xs,series))
    den = sum((x-mx)**2 for x in xs)
    return num/den if den else 0

def pct(v): return f"{v*100:.1f}%" if v is not None else "N/A"
def fmt(v, d=2): return f"{v:,.{d}f}" if v is not None else "N/A"

scorecards = {}

for tk, d in D.items():
    sc = {}
    notes = {}

    price = d.get('price') or 0
    mktcap = d.get('market_cap') or 0
    beta = d.get('beta') or 1.0
    shares = d.get('shares') or 0
    ev = d.get('ev') or 0
    fcf = d.get('fcf') or 0
    payout = d.get('payout_ratio') or 0
    roe_ttm = d.get('roe') or 0
    net_margin = d.get('net_margin') or 0
    op_margin = d.get('operating_margin') or 0
    gross_margin_info = d.get('gross_margin') or 0
    insider_pct = d.get('insider_pct') or 0
    debt = d.get('debt_total') or 0
    cash = d.get('cash') or 0
    peg = d.get('peg')
    pe = d.get('pe_trailing')

    rev = d['revenue_series']
    ni = d['net_income_series']
    gp = d['gross_profit_series']
    oi = d['operating_income_series']
    ebit_s = d['ebit_series']
    da = d['da_series']
    capex_raw = d['capex_series']
    capex = [abs(x) for x in capex_raw]
    divs = d['dividends_series']
    bbs = d['buybacks_series']
    wc = d['wc_change_series']
    eq = d['equity_series']
    assets = d['total_assets_series']
    gw = d['goodwill_series']
    td = d['total_debt_series']
    re = d['retained_earnings_series']
    cash_s = d['cash_series']
    sh_s = d['shares_series']

    # T1: Business Simplicity
    t1 = 0
    sector = d.get('sector','')
    industry = d.get('industry','')
    simple_biz = tk in ['AAPL','MSFT','GOOGL','V','JPM','NOC','KHC','NVDA']
    if simple_biz: t1 += 4
    elif tk in ['META','UNH','AMZN']: t1 += 3
    else: t1 += 2
    t1 += 3
    ages = {'AAPL':48,'MSFT':49,'GOOGL':26,'AMZN':30,'META':20,'TSLA':21,'JPM':25,'V':66,'UNH':46,'KHC':150,'NOC':100,'NVDA':31}
    age = ages.get(tk, 20)
    if age >= 10: t1 += 2
    complex_biz = tk in ['AMZN','GOOGL']
    if not complex_biz: t1 += 1
    sc['T1'] = min(10, t1)
    notes['T1'] = f"sector={sector}, age~{age}yr"

    # T2: Consistent Operating History
    t2 = 0
    if len(ni) >= 5:
        ni_now = ni[0]; ni_5 = ni[min(4, len(ni)-1)]
        eps_cagr5 = cagr(ni_now, ni_5, 5)
        eps_cagr10 = cagr(ni[0], ni[min(9,len(ni)-1)], min(10,len(ni)-1)) if len(ni)>=8 else eps_cagr5
        pos_years = sum(1 for x in ni[:10] if x > 0)
        tot_years = min(10, len(ni))
        mean_ni = statistics.mean(ni[:10])
        cv = (statistics.stdev(ni[:10])/abs(mean_ni)) if len(ni)>=3 and mean_ni != 0 else None
        if eps_cagr10 and eps_cagr10 > 0.08: t2 += 3
        if eps_cagr5 and eps_cagr5 > 0.05: t2 += 2
        if cv is not None:
            if cv < 0.20: t2 += 2
            elif cv < 0.40: t2 += 1
        if pos_years == tot_years: t2 += 3
        elif pos_years/tot_years >= 0.8: t2 += 1
        notes['T2'] = f"EPS_CAGR5={pct(eps_cagr5)}, EPS_CAGR10={pct(eps_cagr10)}, CV={fmt(cv,2) if cv else 'N/A'}, pos_yrs={pos_years}/{tot_years}"
    else:
        t2 = 5
        notes['T2'] = "Insufficient NI history"
    sc['T2'] = min(10, t2)

    # T3: Moat
    t3 = 0
    roic_spread = None
    wacc_val = RF + beta*ERP
    if ebit_s and td and eq and cash_s:
        ebit_v = ebit_s[0]
        tax_rate = 0.21
        if d['pretax_income_series'] and d['tax_provision_series'] and d['pretax_income_series'][0]:
            tax_rate = max(0.10, min(0.35, d['tax_provision_series'][0]/d['pretax_income_series'][0]))
        ic = (td[0] if td else 0) + (eq[0] if eq else 0) - (cash_s[0] if cash_s else 0)
        roic = ebit_v*(1-tax_rate)/ic if ic > 0 else None
        int_exp = abs(d['interest_expense_series'][0]) if d['interest_expense_series'] else (debt*0.04)
        rd = int_exp/debt if debt else 0.04
        e_ratio = mktcap/(mktcap+debt) if (mktcap+debt) else 0.8
        d_ratio = 1 - e_ratio
        re_cost = RF + beta*ERP
        wacc_val = e_ratio*re_cost + d_ratio*rd*(1-tax_rate)
        roic_spread = (roic - wacc_val) if roic else None
        if roic_spread is not None:
            if roic_spread > 0.10: t3 += 4
            elif roic_spread > 0.05: t3 += 3
            elif roic_spread > 0: t3 += 1
        notes['T3'] = f"ROIC={pct(roic)}, WACC={pct(wacc_val)}, Spread={pct(roic_spread)}"
    else:
        notes['T3'] = f"ROIC=N/A, WACC={pct(wacc_val)}"
    if rev and gp and len(rev)>=4 and len(gp)>=4:
        gm_series = [gp[i]/rev[i] for i in range(min(5,len(rev),len(gp))) if rev[i]]
        gm_slope = slope(list(reversed(gm_series)))
        if gm_slope > 0: t3 += 3
        elif abs(gm_slope) < 0.005: t3 += 2
        notes['T3'] += f", GM_slope={gm_slope*100:.2f}%/yr"
    else:
        t3 += 2
    sg = roe_ttm * (1 - payout)
    if sg > 0.10: t3 += 2
    elif sg > 0.05: t3 += 1
    notes['T3'] += f", SustGrowth={pct(sg)}"
    sc['T3'] = min(10, t3)

    # T4: Capital Allocation
    t4 = 0
    div_ttm = abs(divs[0]) if divs else 0
    bb_ttm = abs(bbs[0]) if bbs else 0
    sh_yield = (div_ttm + bb_ttm)/mktcap if mktcap else 0
    if sh_yield > 0.05: t4 += 3
    elif sh_yield > 0.02: t4 += 2
    gw_v = gw[0] if gw else 0
    asset_v = assets[0] if assets else 0
    gw_ratio = gw_v/asset_v if asset_v else 0
    if gw_ratio < 0.20: t4 += 2
    if roic_spread and roic_spread > 0: t4 += 3
    elif roic_spread and roic_spread > -0.02: t4 += 1
    bv_ps_raw = d.get('book_value_ps')
    pb = price/bv_ps_raw if bv_ps_raw and bv_ps_raw > 0 else None
    if pb and pb < 3: t4 += 2
    elif bb_ttm > 0: t4 += 1
    notes['T4'] = f"SH_yield={pct(sh_yield)}, GW_ratio={pct(gw_ratio)}, P/B={fmt(pb,1) if pb else 'N/A'}"
    sc['T4'] = min(10, t4)

    # T5: Management Candor
    t5 = 0
    if insider_pct > 0.05: t5 += 3
    elif insider_pct > 0.01: t5 += 2
    eg = d.get('earnings_growth') or 0
    if eg > 0: t5 += 2
    if div_ttm > 0 and payout < 0.8: t5 += 2
    elif div_ttm == 0: t5 += 1
    notes['T5'] = f"Insider={pct(insider_pct)}, EPS_growth={pct(eg)}, payout={pct(payout)}"
    sc['T5'] = min(10, t5)

    # T6: Resist Institutional Imperative
    t6 = 0
    if sh_s and len(sh_s) >= 4:
        sh_now = sh_s[0]; sh_5 = sh_s[min(4,len(sh_s)-1)]
        dil = (sh_now - sh_5)/sh_5 if sh_5 else 0
        if dil < 0: t6 += 4
        elif dil < 0.05: t6 += 2
        notes['T6'] = f"Share_dilution={pct(dil)}"
    else:
        if bb_ttm > 0: t6 += 3
        dil = None
        notes['T6'] = "No share series, buybacks proxy"
    gw_now = gw[0] if gw else 0
    gw_5 = gw[min(4,len(gw)-1)] if gw and len(gw)>=4 else gw_now
    gw_change = gw_now - gw_5
    ni_cum5 = sum(x for x in ni[:5] if x > 0) if ni else 0
    acq_intensity = gw_change/ni_cum5 if ni_cum5 > 0 and gw_change > 0 else 0
    if acq_intensity < 0.10: t6 += 3
    elif acq_intensity < 0.25: t6 += 2
    if rev and len(rev)>=4 and capex and len(capex)>=4:
        rev_g = cagr(rev[0], rev[min(4,len(rev)-1)], 4)
        cap_v5 = capex[min(4,len(capex)-1)]
        cap_g = cagr(capex[0], cap_v5, 4) if cap_v5 and cap_v5 > 0 else None
        ce = rev_g/cap_g if cap_g and cap_g > 0 and rev_g else None
        if ce and ce > 1.5: t6 += 3
        notes['T6'] += f", AcqInt={fmt(acq_intensity,2)}, CapExEff={fmt(ce,1) if ce else 'N/A'}"
    sc['T6'] = min(10, t6)

    # T7: Return on Equity
    t7 = 0
    roe_5yr_avg = None
    lev_distort = False
    if rev and ni and eq and assets and len(rev)>=1 and len(ni)>=1:
        roe_series = []
        for i in range(min(5,len(ni),len(eq),len(rev))):
            if rev[i] and eq[i] and eq[i] > 0:
                npm_i = ni[i]/rev[i]
                at_i = rev[i]/(assets[i] if i<len(assets) and assets[i] else rev[i])
                em_i = (assets[i] if i<len(assets) and assets[i] else rev[i])/eq[i]
                roe_series.append(npm_i*at_i*em_i)
        roe_5yr_avg = statistics.mean(roe_series) if roe_series else roe_ttm
        roe_trend = slope(list(reversed(roe_series)))
        npm0 = ni[0]/rev[0] if rev[0] else 0
        avg_assets = (assets[0]+assets[1])/2 if len(assets)>=2 else assets[0]
        at0 = rev[0]/avg_assets if avg_assets else 0
        avg_eq = (eq[0]+eq[1])/2 if len(eq)>=2 else eq[0]
        em0 = avg_assets/avg_eq if avg_eq and avg_eq > 0 else None
        lev_distort = (em0 > 3.0 and roe_5yr_avg > 0.20) if em0 else False
        quality_roe = not lev_distort
        if roe_5yr_avg > 0.20 and quality_roe: t7 += 4
        elif roe_5yr_avg > 0.15: t7 += 3
        elif roe_5yr_avg > 0.10: t7 += 2
        if roe_trend > 0: t7 += 2
        if not lev_distort: t7 += 2
        else: t7 -= 2
        if all(r > 0.15 for r in roe_series): t7 += 2
        notes['T7'] = f"ROE_5yr={pct(roe_5yr_avg)}, LevDist={lev_distort}, NPM={pct(npm0)}, AT={fmt(at0,2)}, EM={fmt(em0,1) if em0 else 'N/A'}"
    else:
        t7 = 5; notes['T7'] = "Insufficient data"
    sc['T7'] = max(0, min(10, t7))

    # T8: Owner Earnings
    t8 = 0
    oe = None; oe_ps = None; oe_cagr = None; oe_yield = None
    if ni and da and capex and len(ni)>=1 and len(da)>=1 and len(capex)>=1:
        ni_v = ni[0]; da_v = da[0]; cap_v = capex[0]
        wc_v = wc[0] if wc else 0
        maint_capex = min(da_v, cap_v*0.65)
        oe = ni_v + da_v - maint_capex - wc_v
        oe_yield = oe/ev if ev and ev > 0 else None
        if oe_yield:
            if oe_yield > 0.06: t8 += 4
            elif oe_yield > 0.04: t8 += 3
            elif oe_yield > 0.02: t8 += 1
        fcf_conv = fcf/ni_v if fcf and ni_v and ni_v > 0 else None
        if fcf_conv:
            if fcf_conv > 0.90: t8 += 2
            elif fcf_conv > 0.80: t8 += 1
        if len(ni)>=5 and len(da)>=5 and len(capex)>=4:
            ni5 = ni[4]; da5 = da[4]; cap5 = capex[min(4,len(capex)-1)]
            maint5 = min(da5, cap5*0.65)
            wc5 = wc[4] if wc and len(wc)>=5 else 0
            oe5 = ni5 + da5 - maint5 - wc5
            oe_cagr = cagr(oe, oe5, 5) if oe5 > 0 else None
            if oe_cagr and oe_cagr > 0.10: t8 += 2
            elif oe_cagr and oe_cagr > 0.05: t8 += 1
        oe_ps = oe/shares if shares else None
        if oe_cagr and sh_s and len(sh_s)>=4:
            sh5_v = sh_s[min(4,len(sh_s)-1)]
            share_cagr = cagr(sh_s[0], sh5_v, 4)
            if share_cagr and share_cagr < 0: t8 += 2
        notes['T8'] = f"OE={fmt(oe/1e9,2)}B, OE_yield={pct(oe_yield)}, FCF_conv={fmt(fcf_conv,2) if fcf_conv else 'N/A'}, OE_CAGR5={pct(oe_cagr)}"
    else:
        t8 = 5; notes['T8'] = "Insufficient data"
    sc['T8'] = min(10, t8)

    # T9: Profit Margins
    t9 = 0
    if net_margin > 0.20: t9 += 3
    elif net_margin > 0.10: t9 += 2
    elif net_margin > 0.05: t9 += 1
    if op_margin > 0.25: t9 += 3
    elif op_margin > 0.15: t9 += 2
    if rev and gp and ni and oi and len(rev)>=4:
        gm_s = [gp[i]/rev[i] for i in range(min(5,len(gp),len(rev))) if rev[i]]
        om_s = [oi[i]/rev[i] for i in range(min(5,len(oi),len(rev))) if rev[i]]
        nm_s = [ni[i]/rev[i] for i in range(min(5,len(ni),len(rev))) if rev[i]]
        gm_t = slope(list(reversed(gm_s))) if gm_s else 0
        om_t = slope(list(reversed(om_s))) if om_s else 0
        nm_t = slope(list(reversed(nm_s))) if nm_s else 0
        pos_trends = sum(1 for x in [gm_t, om_t, nm_t] if x > 0)
        if pos_trends == 3: t9 += 2
        elif pos_trends >= 2: t9 += 1
        if om_t > 0: t9 += 2
        notes['T9'] = f"NM={pct(net_margin)}, OM={pct(op_margin)}, GM_trend={gm_t*100:.2f}%, OM_trend={om_t*100:.2f}%, NM_trend={nm_t*100:.2f}%"
    else:
        notes['T9'] = f"NM={pct(net_margin)}, OM={pct(op_margin)}"
    sc['T9'] = min(10, t9)

    # T10: Retained Earnings Create Value
    t10 = 0
    if re and len(re)>=4 and mktcap:
        re_now = re[0]; re_5 = re[min(4,len(re)-1)]
        retained_accum = re_now - re_5
        price_5 = d.get('price_5yr_ago')
        mktcap_5 = price_5*shares if price_5 and shares else None
        mktcap_change = mktcap - mktcap_5 if mktcap_5 else None
        vcr = mktcap_change/retained_accum if mktcap_change and retained_accum and retained_accum > 0 else None
        if vcr:
            if vcr > 2.0: t10 += 4
            elif vcr > 1.0: t10 += 3
            elif vcr > 0.5: t10 += 1
        if eq and len(eq)>=4 and sh_s and len(sh_s)>=4 and sh_s[0] and sh_s[min(4,len(sh_s)-1)]:
            bv_now_calc = eq[0]/sh_s[0]
            bv_5_calc = eq[min(4,len(eq)-1)]/sh_s[min(4,len(sh_s)-1)]
            bv_cagr = cagr(bv_now_calc, bv_5_calc, 4) if bv_now_calc and bv_5_calc and bv_5_calc > 0 else None
            if bv_cagr and bv_cagr > 0.10: t10 += 3
            elif bv_cagr and bv_cagr > 0.05: t10 += 2
        else:
            bv_cagr = None
        pos_re_yrs = sum(1 for x in re[:5] if x > 0)
        if pos_re_yrs >= 4: t10 += 3
        notes['T10'] = f"VCR={fmt(vcr,1) if vcr else 'N/A'}x, BV_CAGR={pct(bv_cagr)}, RE_pos_yrs={pos_re_yrs}/5"
    else:
        t10 = 5; notes['T10'] = "Insufficient data"
    sc['T10'] = min(10, t10)

    # T11: Intrinsic Value DCF
    oe_base = oe if oe and oe > 0 else (fcf if fcf and fcf > 0 else None)
    iv_cons = None; iv_ps_val = None; mos = None
    if oe_base and shares and shares > 0:
        oe_cagr_v = oe_cagr if oe_cagr else 0.07
        eg_v = d.get('earnings_growth') or 0.07
        g1_raw = oe_cagr_v*0.75 if oe_cagr_v else eg_v*0.75
        g1 = max(0.03, min(0.20, g1_raw))
        g2 = 0.03
        r_dcf = max(0.09, min(0.14, RF + beta*ERP))
        pv1 = sum(oe_base*(1+g1)**t/(1+r_dcf)**t for t in range(1,11))
        oe_yr10 = oe_base*(1+g1)**10
        tv = oe_yr10*(1+g2)/(r_dcf-g2)
        pv2 = tv/(1+r_dcf)**10
        iv_total = pv1 + pv2
        iv_ps_val = iv_total/shares
        iv_cons = iv_ps_val*0.75
        mos = (iv_cons - price)/iv_cons if iv_cons else None
        t11 = 0
        if mos is not None:
            if price < iv_cons*0.50: t11 = 10
            elif price < iv_cons*0.75: t11 = 8
            elif price < iv_cons*1.00: t11 = 5
            elif price < iv_cons*1.25: t11 = 2
        notes['T11'] = f"OE_base={fmt(oe_base/1e9,2)}B, g1={pct(g1)}, r={pct(r_dcf)}, IV_ps=${fmt(iv_ps_val,0)}, IV_cons=${fmt(iv_cons,0)}, Price=${fmt(price,2)}, MOS={pct(mos)}"
    else:
        t11 = 3
        notes['T11'] = "Cannot compute DCF (no owner earnings)"
    sc['T11'] = min(10, t11)

    # T12: Margin of Safety
    t12 = 0
    if iv_cons and mos is not None:
        q_score = (sc['T3'] + sc['T7'] + sc['T9'])/30
        req_mos = 0.40 - q_score*0.20
        mos_excess = mos - req_mos
        if mos_excess > 0.25: t12 = 10
        elif mos_excess > 0.10: t12 = 7
        elif mos_excess > 0: t12 = 4
        elif mos_excess > -0.10: t12 = 2
        if peg and peg < 1.0: t12 = min(10, t12+2)
        ev_fcf_ratio = ev/fcf if ev and fcf and fcf > 0 else None
        if ev_fcf_ratio and ev_fcf_ratio < 15: t12 = min(10, t12+2)
        notes['T12'] = f"MOS={pct(mos)}, ReqMOS={pct(req_mos)}, Excess={pct(mos_excess)}, PEG={fmt(peg,1) if peg else 'N/A'}, EV/FCF={fmt(ev_fcf_ratio,1) if ev_fcf_ratio else 'N/A'}"
    else:
        t12 = 2
        notes['T12'] = "IV not available"
    sc['T12'] = min(10, t12)

    # Weighted Score
    W = {'T1':0.05,'T2':0.08,'T3':0.10,'T4':0.07,'T5':0.03,'T6':0.03,
         'T7':0.10,'T8':0.10,'T9':0.10,'T10':0.08,'T11':0.13,'T12':0.13}
    weighted = sum(sc[k]*W[k] for k in W)*10

    def rating(s):
        if s>=80: return "STAR5 Exceptional"
        if s>=65: return "STAR4 Strong"
        if s>=50: return "STAR3 Good"
        if s>=35: return "STAR2 Fair"
        return "STAR1 Weak"

    scorecards[tk] = {
        'scores': sc, 'notes': notes, 'weighted': weighted, 'rating': rating(weighted),
        'price': price, 'iv_cons': iv_cons, 'iv_ps': iv_ps_val, 'mos': mos,
        'oe_ps': oe_ps, 'oe_yield': oe_yield, 'roe_ttm': roe_ttm,
        'roic_spread': roic_spread,
    }

# OUTPUT
print(f"BUFFETT PORTFOLIO SCORECARD  {TODAY}")
print("-"*105)
header = f"{'TICKER':<7} {'T1':>3} {'T2':>3} {'T3':>3} {'T4':>3} {'T5':>3} {'T6':>3} {'T7':>3} {'T8':>3} {'T9':>3} {'T10':>3} {'T11':>3} {'T12':>3}  {'SCORE':>6}  RATING"
print(header)
print("-"*105)

sorted_tickers = sorted(scorecards.keys(), key=lambda x: -scorecards[x]['weighted'])
for tk in sorted_tickers:
    s = scorecards[tk]
    sc2 = s['scores']
    row_str = f"{tk:<7} {sc2['T1']:>3} {sc2['T2']:>3} {sc2['T3']:>3} {sc2['T4']:>3} {sc2['T5']:>3} {sc2['T6']:>3} {sc2['T7']:>3} {sc2['T8']:>3} {sc2['T9']:>3} {sc2['T10']:>3}  {sc2['T11']:>3}  {sc2['T12']:>3}  {s['weighted']:>6.1f}  {s['rating']}"
    print(row_str)

print("-"*105)
print()

tenet_names = {
    'T1':'Business Simplicity','T2':'Consistent Oper. History','T3':'Long-term Prospects/Moat',
    'T4':'Capital Allocation','T5':'Management Candor','T6':'Resist Inst. Imperative',
    'T7':'Return on Equity','T8':'Owner Earnings','T9':'Profit Margins',
    'T10':'Retained Earnings Value','T11':'Intrinsic Value (DCF)','T12':'Margin of Safety'
}

for tk in sorted_tickers:
    s = scorecards[tk]; sc2 = s['scores']; nt = s['notes']
    print(f"\n{'='*70}")
    print(f"  BUFFETT SCORECARD  {tk}  {TODAY}")
    print(f"{'='*70}")
    print(f"  {'TENET':<32} {'RAW':>5}  {'WT':>5}  {'CONTRIB':>7}")
    print("  " + "-"*53)
    for tn in ['T1','T2','T3','T4','T5','T6','T7','T8','T9','T10','T11','T12']:
        contrib = sc2[tn]*W[tn]*10
        print(f"  {tenet_names[tn]:<32} {sc2[tn]:>3}/10  {W[tn]*100:>4.0f}%  {contrib:>6.1f}")
    print("  " + "-"*53)
    print(f"  {'WEIGHTED TOTAL':<32}              {s['weighted']:>6.1f} / 100")
    print(f"  {'RATING':<32}              {s['rating']}")
    print()
    print("  KEY METRICS")
    if s['price']: print(f"    Current Price:          ${s['price']:>8.2f}")
    if s['iv_cons']: print(f"    IV (Conservative):      ${s['iv_cons']:>8.0f}")
    if s['mos'] is not None: print(f"    Margin of Safety:       {pct(s['mos']):>8}")
    print(f"    ROE (TTM):              {pct(s['roe_ttm']):>8}")
    if s['roic_spread'] is not None: print(f"    ROIC Spread:            {pct(s['roic_spread']):>8}")
    if s['oe_yield'] is not None: print(f"    OE Yield:               {pct(s['oe_yield']):>8}")
    print()
    print("  NOTES PER TENET:")
    for tn in ['T1','T2','T3','T4','T5','T6','T7','T8','T9','T10','T11','T12']:
        print(f"    {tn}: {nt.get(tn,'')}")
