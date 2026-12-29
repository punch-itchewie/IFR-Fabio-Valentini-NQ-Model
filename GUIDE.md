# Plain-language guide

[Back to the project overview](README.md)

This guide explains what each research file shows. No programming knowledge is needed for the results files.

## The project in one minute

- **Market:** E-mini Nasdaq-100 futures (NQ).
- **Research idea:** Test whether price location, orderflow and market-response evidence can support a systematic Fabio-style entry.
- **Current run:** Long-only historical simulation for 2024 Q2, with one contract per trade.
- **Result:** 17 closed trades, 9 wins and 8 losses; net result +$5,296.90 after $73.10 of fees.
- **Status:** A small development sample—not an untouched out-of-sample test, live record or promise of future returns.

The state score combines fixed, explicitly chosen weights. This script does not train a machine-learning model or claim a fitted Bayesian posterior.

## 1. Results summary

Open [results.md](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/results.md) first. It lists the run settings, headline results, evidence files and QC charts. It also reconciles the trade and order counts.

## 2. Code

Open [ifr_fabio_v03_state_filter.py](src/ifr_fabio_v03_state_filter.py) when you want to inspect how the simulation works.

| Code section | Plain-language purpose |
|---|---|
| `Initialize` | Sets the dates, starting cash, NQ tick data and research parameters. |
| `OnData`, `_take_trade`, `_take_quote` | Receives market data and records trade and quote activity. |
| `_on_bar` | Builds one-minute decisions: breakout, return to zone, entry checks and order submission. |
| `_finalize_profile`, `_pick_zone` | Calculates the value area and low-volume zones used for trade location. |
| `_features`, `_state_probability` | Measures the evidence and combines it into a fixed-weight state score. |
| `OnOrderEvent` | Confirms an entry fill and records its stop, target and evidence. |
| `_manage` | Exits at the stop, target or end-of-day time limit. |
| `_diag_day` | Writes counters that help explain what the model did or blocked. |

For the saved comparison, `use_state_filter=True` and `allow_shorts=False`.

## 3. Trades CSV

Open the [trades file](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/Calculating%20Yellow%20Green%20Falcon_trades.csv). Each row is one completed trade, from entry to exit.

| Column | Meaning |
|---|---|
| `Entry Time`, `Exit Time` | When the trade opened and closed. These exported timestamps are UTC. |
| `Direction` | `Buy` means a long trade. All 17 saved trades are long. |
| `Entry Price`, `Exit Price` | Actual simulated fill prices. |
| `Quantity` | Number of contracts; every saved trade uses one. |
| `P&L`, `Fees` | Gross trade profit/loss and its separate fees. Net trade result = P&L − fees. |
| `MAE`, `MFE` | Worst and best unrealised movement during the trade, in account currency. |
| `Drawdown` | Profit given back before the trade closed. |
| `IsWin` | `1` = winning trade; `0` = losing trade. |
| `Order Ids` | Links the trade to its entry and exit orders. |

**Check:** The 17 rows contain 9 wins and 8 losses. Gross P&L of $5,370.00 less $73.10 fees gives **+$5,296.90 net**.

## 4. Orders CSV

Open the [orders file](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/Calculating%20Yellow%20Green%20Falcon_orders.csv). Each row is one order.

- **Positive quantity:** buy to enter a long trade.
- **Negative quantity:** sell to exit.
- **Blank `Tag`:** entry order.
- **`stop` or `target` in `Tag`:** reason for the exit.
- **`Status`:** whether the order filled; all 34 saved orders show `Filled`.
- **Times:** UTC in this CSV; the QuantConnect on-screen tables use Eastern Time.

**Check:** 34 orders = 17 entries + 17 exits. The exits comprise 9 targets and 8 stops.

## 5. Diagnostic log

Open the [saved log](src/backtests/2024-q2-v03-calculating-yellow-green-falcon/Calculating%20Yellow%20Green%20Falcon_logs.txt). It explains the model’s decisions; it is not another profit report.

&gt; **Important:** This is a partial log. QuantConnect stopped it at the 10 KB log limit on 16 May 2024, so it does not cover the whole quarter. Use the trades and orders CSVs for complete run counts.

| Log label | Meaning |
|---|---|
| `CONTRACT` | The futures contract selected for trading. |
| `TICKS`, `TRADE`, `QUOTE` | Early checks confirming that market data arrived. |
| `DAILY_RESET` | A new trading day reset the daily counters. |
| `BREAKOUT` | Price closed beyond the relevant value-area boundary. |
| `ZONE` | Price returned to the selected trade zone. |
| `CANDIDATE` | A setup reached the entry checks. |
| `OFITRACE` | Example quote changes behind the orderflow calculation. |
| `SUBMIT` | An entry order was sent; includes quantity, stop, target and state score. |
| `LONG` | A long entry filled and its evidence was recorded. |
| `ENTRY_NOT_FILLED` | An entry was invalid or cancelled. |
| `PROFILE` | Value-area high, value-area low and the number of low-volume zones. |
| `DIAG` | Daily diagnostic counters. |

In `DIAG`, `r` is the current regime, `t` is trades today and `p` shows whether a position is open. `B/Z/C/G` count breakouts, zones, candidates and orderflow-gate passes. `M/R/S/I/O` count max-trade blocks, risk blocks, state blocks, invalid orders and filled entries. Apart from `r`, `t` and `p`, these counters are running totals for the run.

## What this evidence can—and cannot—show

The files support inspection of the saved development run and its order handling. They do not isolate the state filter’s effect, establish performance on unseen data, or demonstrate live execution. The v0.2 comparison is reported in the overview, but v0.2 source files and exports are not yet included.
