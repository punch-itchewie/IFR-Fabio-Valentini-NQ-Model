IFR Fabio — NQ Orderflow Research
From discretionary tape reading to a measurable market state
![IFR Fabio research workflow](workflow.png.png)
> **Research question:** Can VA/LVN structure, orderflow and market-response evidence support a systematic Fabio-style trade decision?
Current development snapshot
Model	Period	Trades	Win rate	Net result	Net PF	Max drawdown	Invalid entries
v0.2 — Casual Orange Albatross	2024 Q2	28	28.6%	−$6,020.40	0.534	25.70%	13
v0.3 — Calculating Yellow Green Falcon	2024 Q2	17	52.9%	+$5,296.90	3.06	4.20%	0
Engineering verified: 34/34 CYGF orders filled, one-contract sizing and confirmed-fill state handling.
> **Research status:** Small-sample development result—not untouched out-of-sample validation or a claim of live profitability. The state filter’s separate contribution remains under investigation.
Evidence scope: The v0.3 code and exports are linked below. The v0.2 row is a reported comparison; its code and exports are not yet included in this repository.
Quick Start
What it does: This research model studies E-mini Nasdaq-100 (NQ) futures. It looks for long entries after price breaks above its value area, returns to a selected zone, and passes orderflow and market-state checks. It runs historical backtests only; it does not place live trades.
You need: A QuantConnect account with access to NQ futures tick data and cloud backtesting. No local Python installation is required.
Open the complete v0.3 script, select Raw, and copy all the code.
In QuantConnect, create or open a Python project in Algorithm Lab. Replace everything in `main.py` with the copied code.
Leave these reproduction settings unchanged:
Period: 1 April–30 June 2024; starting cash: $25,000
Market/data: NQ futures, tick resolution; time zone: New York
Direction: long only; size: one contract; maximum: two entries per day
State filter: on, threshold 0.50; target: 2.5R; planned risk cap: $500
Select Backtest and wait for the results page.
Download evidence from the results page: Trades → Download Trades, Orders → Download Orders, and Logs → Download Logs. For the full results file, use Overview → Download Results.
Compare the exports with the saved v0.3 results. CSV timestamps are UTC. Changes to QuantConnect data or its LEAN engine may change a later run. For screen-by-screen help, use the QuantConnect results guide.
<!-- Add the public QuantConnect backtest here when supplied:
[Public QuantConnect backtest](PASTE_PUBLIC_QC_URL_HERE)
Research framework
Change-point detection: CUSUM evidence for possible regime change
Price-impact calculus: continuous √Q impact and absorption residuals
Hawkes proxy: signed-flow persistence and lag-one excitation
Bayesian state filtering: fixed-prior evidence pooling—not a learned posterior
Explore the evidence
New here? Read the plain-language guide, then inspect the files in this order: results → trades → orders → logs → code.
Plain-language guide
Complete v0.3 QC script
CYGF results summary and charts
Trades CSV
Orders CSV
Partial QC diagnostic log — stops at QuantConnect’s 10 KB log limit
Next controlled experiment
Run the identical model with `use_state_filter=False` to isolate the state filter’s contribution before testing an unseen period.
---
AI-assisted quantitative research and development. Inspired by publicly taught methods attributed to Fabio Valentini; no affiliation or endorsement is implied.
