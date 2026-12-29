# IFR Fabio — NQ Orderflow Research

### From discretionary tape reading to a measurable market state

![IFR Fabio research workflow](workflow.png.png)

&gt; **Research question:** Can VA/LVN structure, orderflow and market-response evidence support a systematic Fabio-style trade decision?

## Current development snapshot

| Model | Period | Trades | Win rate | Net result | Net PF | Max drawdown | Invalid entries |
|---|---|---:|---:|---:|---:|---:|---:|
| v0.2 — Casual Orange Albatross | 2024 Q2 | 28 | 28.6% | −$6,020.40 | 0.534 | 25.70% | 13 |
| **v0.3 — Calculating Yellow Green Falcon** | **2024 Q2** | **17** | **52.9%** | **+$5,296.90** | **3.06** | **4.20%** | **0** |

**Engineering verified:** 34/34 CYGF orders filled, one-contract sizing and confirmed-fill state handling.

&gt; **Research status:** Small-sample development result—not untouched out-of-sample validation or a claim of live profitability. The state filter’s separate contribution remains under investigation.

**Evidence scope:** The v0.3 code and exports are linked below. The v0.2 row is a reported comparison; its code and exports are not yet included in this repository.

## Quick Start

**What it does:** This research model studies E-mini Nasdaq-100 (NQ) futures. It looks for long entries after price breaks above its value area, returns to a selected zone, and passes orderflow and market-state checks. It runs historical backtests only; it does not place live trades.

**You need:** A [QuantConnect](https://www.quantconnect.com/) account with access to NQ futures tick data and cloud backtesting. No local Python installation is required.

1. Open the [complete v0.3 script](src/ifr_fabio_v03_state_filter.py), select **Raw**, and copy all the code.
2. In QuantConnect, create or open a **Python** project in Algorithm Lab. Replace everything in `main.py` with the copied code.
3. Leave these reproduction settings unchanged:
   - **Period:** 1 April–30 June 2024; **starting cash:** $25,000
   - **Market/data:** NQ futures, tick resolution; **time zone:** New York
   - **Direction:** long only; **size:** one contract; **maximum:** two entries per day
   - **State filter:** on, threshold 0.50; **target:** 2.5R; **planned risk cap:** $500
4. Select **Backtest** and wait for the results page.
5. Download evidence from the results page: **Trades → Download Trades**, **Orders → Download Orders**, and **Logs → Download Logs**. For the full results file, use **Overview → Download Results**.

Compare the exports with the [saved v0.3 results](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/results.md). CSV timestamps are UTC. Changes to QuantConnect data or its LEAN engine may change a later run. For screen-by-screen help, use the [QuantConnect results guide](https://www.quantconnect.com/docs/v2/cloud-platform/backtesting/results).

&lt;!-- Add the public QuantConnect backtest here when supplied:
[Public QuantConnect backtest](PASTE_PUBLIC_QC_URL_HERE)
--&gt;

## Research framework

- **Change-point detection:** CUSUM evidence for possible regime change
- **Price-impact calculus:** continuous √Q impact and absorption residuals
- **Hawkes proxy:** signed-flow persistence and lag-one excitation
- **Bayesian state filtering:** fixed-prior evidence pooling—not a learned posterior

## Explore the evidence

**New here?** Read the [plain-language guide](GUIDE.md), then inspect the files in this order: results → trades → orders → logs → code.

- [Plain-language guide](GUIDE.md)
- [Complete v0.3 QC script](src/ifr_fabio_v03_state_filter.py)
- [CYGF results summary and charts](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/results.md)
- [Trades CSV](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/Calculating%20Yellow%20Green%20Falcon_trades.csv)
- [Orders CSV](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/Calculating%20Yellow%20Green%20Falcon_orders.csv)
- [Partial QC diagnostic log](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/Calculating%20Yellow%20Green%20Falcon_logs.txt) — stops at QuantConnect’s 10 KB log limit

## Next controlled experiment

Run the identical model with `use_state_filter=False` to isolate the state filter’s contribution before testing an unseen period.

---

AI-assisted quantitative research and development. Inspired by publicly taught methods attributed to Fabio Valentini; no affiliation or endorsement is implied.
