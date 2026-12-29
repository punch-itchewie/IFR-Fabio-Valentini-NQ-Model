# IFR Fabio v0.3 — Calculating Yellow Green Falcon

2024 Q2 development comparison against IFR Fabio v0.2.

![IFR Fabio v0.3 results map](results-map.png)

## Headline results

- 17 completed long trades: 9 wins, 8 losses
- Net profit: +$5,296.90
- Net profit factor: 3.06
- Maximum drawdown: 4.20%
- 34/34 orders filled
- Zero invalid entries

## Saved run settings

| Setting | Value |
|---|---|
| Period | 1 April–30 June 2024 |
| Starting cash | $25,000 |
| Market and data | NQ futures, tick resolution |
| Algorithm time zone | America/New_York |
| Direction | Long only |
| Position size | One contract |
| Entry limit | Two per day |
| State filter | On; threshold 0.50 |
| Target | 2.5R |
| Planned risk cap | $500 |

## Evidence files

- [Trades CSV](Calculating%20Yellow%20Green%20Falcon_trades.csv) — 17 completed trades
- [Orders CSV](Calculating%20Yellow%20Green%20Falcon_orders.csv) — 34 filled orders
- [Partial diagnostic log](Calculating%20Yellow%20Green%20Falcon_logs.txt) — ends at QuantConnect’s 10 KB limit on 16 May 2024
- [Plain-language reading guide](../../../GUIDE.md)

## QC charts

- [Strategy equity, assets and sales volume](QC.1%20strategy%20equity_assests%20sales%20volume.png)
- [Portfolio turnover](QC.2%20portfolio%20turnover.png)
- [Drawdown, capacity and exposure](QC.3%20drawdown_capacity_exposure.png)
- [Benchmark](QC.4%20benchmark.png)
- [Overview](QC.5%20overview%20.png)
- [Rolling statistics](QC.6%20rolling%20statistics.png)

## Reconciliation

- Trades: 17 rows; 9 wins and 8 losses.
- Orders: 34 rows = 17 entries + 17 exits; all filled.
- Exits: 9 targets and 8 stops.
- Gross P&L: $5,370.00; fees: $73.10; **net: $5,296.90**.
- Net profit factor recalculated from the rounded trade rows: 3.0615, displayed as 3.06.

## Limitations

This is a small-sample development result, not untouched out-of-sample validation or live performance. The state filter’s separate contribution remains unproven. The v0.2 comparison is reported in the root overview, but v0.2 code and exports are not yet included in this repository. The saved diagnostic log is partial; use the CSV files for complete trade and order counts.
