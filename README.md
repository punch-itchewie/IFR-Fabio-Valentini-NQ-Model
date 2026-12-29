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

## Research framework

- **Change-point detection:** CUSUM evidence for possible regime change
- **Price-impact calculus:** continuous √Q impact and absorption residuals
- **Hawkes proxy:** signed-flow persistence and lag-one excitation
- **Bayesian state filtering:** fixed-prior evidence pooling—not a learned posterior

## Explore the evidence

- [Complete v0.3 QC script](src/ifr_fabio_v03_state_filter.py)
- [CYGF results summary](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/results.md)
- [Trades CSV](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/trades.csv)
- [Orders CSV](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/orders.csv)
- [QC logs](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/logs.txt)

## Next controlled experiment

Run the identical model with `use_state_filter=False` to isolate the state filter’s contribution before testing an unseen period.

---

AI-assisted quantitative research and development. Inspired by publicly taught methods attributed to Fabio Valentini; no affiliation or endorsement is implied.
