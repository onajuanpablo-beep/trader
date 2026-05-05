# Great Business Analyzer

Evaluate a company (or the full portfolio) against the 15 defining traits of the world's most durable, compounding businesses — distilled from Berkshire Hathaway, Visa, Costco, Microsoft, Constellation Software, Apple, S&P 500 century-long compounders, and the academic work of Buffett, Munger, Thorndike (The Outsiders), and Mauboussin.

## How to invoke

- `/great-business AAPL` — analyze a single ticker
- `/great-business` — analyze the entire portfolio from the database

---

## The 15 Principles

### 1. Durable Competitive Moat
The business earns returns above its cost of capital for 10+ years because of a structural advantage competitors cannot easily replicate.
- **Forms:** brand loyalty (Coca-Cola), switching costs (Microsoft Office), network effects (Visa), low-cost production (Costco), intangible assets (patents, licenses)
- **Test:** ROIC > WACC consistently. If competition erodes margins within 3 years, there is no moat.
- **Hall of fame:** Visa (ROIC ~50%), See's Candies, American Express

### 2. Pricing Power Without Volume Loss
The company raises prices and customers stay — the definition of a strong brand or switching cost.
- **Test:** Gross margin stable or expanding over a decade while unit volumes hold.
- **Hall of fame:** Apple (iPhone ASP rises each cycle), Costco (membership fee raised 4× since 1983)

### 3. Capital-Light Model / High FCF Conversion
Asset-heavy businesses (steel, airlines) destroy wealth in downturns. Great businesses generate owner earnings with minimal reinvestment.
- **Test:** FCF / Net Income > 90%, CapEx / Revenue < 5%
- **Hall of fame:** Visa (CapEx ~2% revenue), Microsoft (cloud transition → near-100% FCF conversion)

### 4. Recurring / Predictable Revenue
Lumpy project revenue is fragile. Subscription, transaction, or consumable repeat revenue compounds.
- **Test:** Revenue CV (coefficient of variation) < 20% over 10 years
- **Hall of fame:** Microsoft 365, Costco memberships, Visa interchange, MSCI indices

### 5. Reinvestment at High Returns (The Compounder's Engine)
Compounding requires both high ROIC *and* the ability to deploy large amounts of capital at those same rates.
- **Test:** Incremental ROIC on new investment ≥ historical ROIC, total reinvestable opportunity large relative to current earnings
- **Hall of fame:** Constellation Software (acquires vertical software at 25%+ ROIC repeatedly), Amazon AWS reinvestment flywheel

### 6. Owner-Operator Capital Allocation
Management acts like a long-term owner, not a short-term EPS maximizer. Buybacks when undervalued, acquisitions with financial discipline, no dilutive empire-building.
- **Test:** Share count falling over 10 years, acquisitions priced < 10× EBIT, no goodwill > 20% of assets from overpriced deals
- **Hall of fame:** Berkshire, Constellation Software, Henry Singleton (Teledyne), Dick Smith (General Dynamics)

### 7. Decentralized / Scalable Operating Model
Bureaucracy and headquarters bloat compress margins as companies grow. The best businesses scale revenue without scaling costs.
- **Test:** Operating leverage — revenue CAGR > opex CAGR over 5 years
- **Hall of fame:** Berkshire (30-person HQ, 400,000 employees), Constellation Software, Visa (transaction volume 10×, headcount 2×)

### 8. Long Runway for Growth (Large TAM)
A great business in a shrinking or tiny market eventually hits a ceiling. Enduring compounders have decades of runway.
- **Test:** TAM growing at ≥ GDP, company's market share < 30% of TAM
- **Hall of fame:** Visa (global cashless transition), Amazon (retail + cloud), Microsoft (enterprise software globally)

### 9. Network Effects / Increasing Returns to Scale
Each new user makes the product more valuable for all existing users, creating a self-reinforcing barrier.
- **Test:** User growth → value per user rising (not falling), churn < 5%
- **Hall of fame:** Visa/Mastercard (merchants need cards consumers have, consumers need cards merchants accept), Google Search, LinkedIn

### 10. Culture of Long-Term Thinking
Companies that optimize for next quarter sacrifice the decade. The best businesses invest through downturns, hire slowly, and fire quickly.
- **Test:** R&D / Revenue stable or growing in downturns, CEO tenure > 7 years, insider ownership > 2%
- **Hall of fame:** Amazon (Bezos letters, Day 1 philosophy), Costco (employee wages 40% above retail average), Berkshire (40+ year holding periods)

### 11. Simple, Understandable Business Model
Complexity hides risks. If you cannot explain how the business makes money in two sentences, management probably can't either.
- **Test:** Revenue drivers ≤ 3, limited regulatory complexity, product/service unchanged in 10 years
- **Hall of fame:** See's Candies, Coca-Cola, Visa, Costco

### 12. Resilience in Downturns (Countercyclical or Acyclical)
Great businesses shrink less than the market in recessions and recover faster. They benefit from competitors' distress.
- **Test:** 2008–2009 and 2020 revenue drawdown < 15%; operating income positive in all cycles
- **Hall of fame:** Costco (members renewed at 90%+ in 2009), Visa (consumer spending recovers fast), MSCI

### 13. Conservative Balance Sheet / Antifragile Financing
Leverage amplifies both gains and losses. Truly great businesses are either debt-free or carry only modest strategic debt.
- **Test:** Net Debt / EBITDA < 2×, interest coverage > 10×
- **Hall of fame:** Berkshire (fortress balance sheet), Visa (essentially debt-free operationally), Apple (net cash position for most of its history)

### 14. High Insider Ownership and Skin in the Game
Managers who own significant equity think like owners. Separation of ownership and control (agency problem) destroys value.
- **Test:** Insider ownership > 5%, no excessive option dilution (SBC / Revenue < 3%)
- **Hall of fame:** Constellation Software (Mark Leonard ~5% stake), Costco (Sinegal held large stake), Berkshire (Buffett ~15%)

### 15. Margin of Safety in Valuation
Even the best business is a bad investment at the wrong price. A 25–40% discount to conservative intrinsic value provides buffer against errors.
- **Test:** Price < 75% of conservative DCF (10-yr owner earnings, 5–7% growth, 9–12% discount rate), PEG < 1.5
- **Hall of fame:** Buffett's GEICO purchase (1976), Coca-Cola (1988), Apple (2016 when PE < 10)

---

## Scoring

For each principle score 0–2:
- **2** = clear evidence, sustained over 5+ years
- **1** = partially present or improving
- **0** = absent or deteriorating

**Total /30 → Rating:**
- 25–30: **Exceptional** — buy and hold indefinitely
- 18–24: **Strong** — high-quality compounder, monitor valuation
- 12–17: **Good** — solid business, some vulnerabilities
-  6–11: **Fair** — cyclical or moat erosion risks
-  0–5:  **Weak** — avoid or short thesis

---

## Instructions

When this skill is invoked:

1. If a ticker is provided, fetch its latest data from the database and pull supplementary info with `yfinance` inside the Jupyter container.
2. If no ticker is provided, loop over `DEFAULT_PORTFOLIO_SHARES` (non-zero positions only).
3. Score each of the 15 principles with evidence drawn from the financial data.
4. Flag the **3 strongest traits** and **3 biggest risks**.
5. Give a **one-paragraph verdict** on whether the business deserves a long-term hold, and at what price it becomes attractive.
6. Output a clean table: `PRINCIPLE | SCORE | EVIDENCE`.
