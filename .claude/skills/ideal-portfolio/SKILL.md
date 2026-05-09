---
name: ideal-portfolio
description: Returns reference balanced-portfolio allocations for US markets — the industry-default Classic 60/40 and a Buffett-style concentrated alternative. Use when the user asks about the "ideal" portfolio, target allocation, what they should own, or wants to compare current holdings (DEFAULT_PORTFOLIO_SHARES in src/config.py) against a reference allocation. Default to Classic 60/40 unless the user asks for the Buffett variant.
---

# Ideal Balanced Portfolio

This skill returns reference allocations for a US-market balanced portfolio. It is for **comparison purposes only** — it does not place trades or read live holdings.

Two reference portfolios are provided:

1. **Classic 60/40** — the default. The most widely used balanced allocation in the industry; the benchmark "moderate" portfolio at Vanguard, Fidelity, BlackRock, target-date funds, and robo-advisors.
2. **Buffett-style concentrated** — alternative for users who prefer a wide-moat single-stock approach over bonds.

When the user asks generically about "the ideal" or "balanced" portfolio, present **Classic 60/40** first. Only show the Buffett variant if they ask for it or want to compare both.

---

## 1. Classic 60/40 (default)

The industry-standard balanced allocation: 60% equities, 40% bonds.

### Target allocation

| Bucket | Weight | Tickers | Rationale |
|---|---:|---|---|
| **US total stock market** | 60% | VTI (or VOO/SPY) | Broad equity exposure; the growth engine |
| **US total bond market** | 40% | BND (or AGG) | Investment-grade aggregate bonds; ballast and income |

Total: 100%. Equity exposure = 60%, fixed income = 40%.

### Boglehead 3-fund variant (international diversification)

Same 60/40 ratio, but splits equities into US/international:

| Bucket | Weight | Ticker |
|---|---:|---|
| US total stock | 40% | VTI |
| International stock (ex-US) | 20% | VXUS |
| US total bond | 40% | BND |

Use this variant when the user mentions international exposure, Bogleheads, or wants more diversification.

### Why 60/40 works

- **Negative-correlation hedge (historically):** stocks and high-grade bonds have moved in opposite directions during most equity drawdowns, smoothing returns.
- **Risk-budgeted, not return-maximized:** designed to reduce sequence-of-returns risk near/in retirement, not beat 100%-equity over 30-year horizons.
- **Caveat:** the negative correlation broke in 2022 when both stocks and bonds fell together (rate-driven). Critics call 60/40 "dead"; defenders point to long-run historical performance. Do not present 60/40 as risk-free.

### Glide path note

A pure 60/40 is age-agnostic. Target-date funds typically run **80/20 or 90/10** for investors 30+ years from retirement and glide toward **40/60 or 30/70** at retirement. If the user mentions their age or time horizon, consider whether 60/40 is appropriate or if a different equity/bond split fits better — and say so.

---

## 2. Buffett-style concentrated (alternative)

For users who prefer concentrated wide-moat stock picking over bonds. Built on Buffett's two consistent recommendations: (1) most investors should own an S&P 500 index fund, and (2) concentrated stock pickers should own a small number of wide-economic-moat businesses held for decades, with meaningful cash on hand for opportunities.

### Target allocation

| Bucket | Weight | Tickers | Rationale |
|---|---:|---|---|
| **S&P 500 index core** | 45% | VOO (or SPY) | Buffett's default recommendation; low-cost broad market exposure |
| **Berkshire Hathaway** | 10% | BRK.B | Diversified wide-moat holding company; access to private deals + float |
| **Wide-moat stock sleeve** | 30% | AAPL 8%, KO 5%, AXP 5%, MCO 4%, V 4%, MA 4% | Buffett-owned or Buffett-style wide-moat franchises with pricing power |
| **Short-term Treasuries (cash)** | 15% | SGOV (or BIL) | "Cash is oxygen" — optionality for downturns; Berkshire-style dry powder |

Total: 100%. Equity exposure = 85%, cash equivalents = 15%, bonds = 0%.

### Why these specific names

- **VOO** — Vanguard S&P 500 ETF, 0.03% expense ratio. The "if I die tomorrow, put 90% of my wife's inheritance here" pick from Buffett's will.
- **BRK.B** — Buffett's own holding company. Free leverage via insurance float, opportunistic capital allocation, no dividend tax drag.
- **AAPL** — Berkshire's largest equity position for years. Consumer ecosystem moat, durable cash generation.
- **KO** — Berkshire holding since 1988. Brand moat, global distribution, dividend compounder.
- **AXP** — Berkshire holding since 1991. Spend-based network effect with affluent customer base.
- **MCO (Moody's)** — Berkshire holding. Duopoly with S&P; regulatory moat in credit ratings.
- **V & MA** — Payment-rail duopoly. Toll-bridge economics. Not Berkshire holdings but archetypally Buffett-esque.
- **SGOV** — iShares 0-3 Month Treasury ETF. Yields T-bill rates with daily liquidity; the modern equivalent of Buffett's $300B+ T-bill stash.

### Caveats

- Buffett himself owns ~99% Berkshire stock personally; this allocation is what he recommends to *others*, not what he does.
- Concentrated single-stock positions carry idiosyncratic risk beyond index investing — the case for them rests on the moat thesis remaining intact.
- This portfolio holds **no bonds**. The 15% short-Treasury cash sleeve is for opportunistic deployment, not duration/income exposure. That makes it more aggressive than Classic 60/40 despite the cash buffer.

---

## How to use this with the project

The user's active holdings are in `src/config.py` as `DEFAULT_PORTFOLIO_SHARES`. To compare:

1. Compute current portfolio market value per ticker using latest close prices from TimescaleDB (`portfolio.get_holdings_value()` style logic).
2. Express each holding as a percentage of total equity + `CASH_BALANCE`.
3. Diff against the target weights of whichever reference the user picked (default: Classic 60/40).
4. Flag holdings that are off-reference (not in the target allocation), gaps (in target but not held), and significant over/underweights.

When presenting a comparison, do NOT recommend specific buys/sells unless the user explicitly asks for rebalancing actions — this skill is reference-only by design.

## Caveats to surface when answering

- This is **not financial advice**. It is a published-philosophy reference allocation.
- "Ideal" is subjective — it depends on age, income, tax situation, risk tolerance, and time horizon.
- Not tax-aware — assumes a tax-advantaged account or that the user handles tax-loss harvesting separately.

## Output format

When invoked:

1. Lead with the **Classic 60/40** allocation table (unless the user asked for Buffett).
2. Briefly note the Buffett alternative exists; offer to switch on request.
3. If `DEFAULT_PORTFOLIO_SHARES` is queryable, provide a side-by-side current-vs-target comparison.
4. Keep the "not financial advice" caveat at the end.
