from AlgorithmImports import *
from collections import deque
import datetime as dt
import json
import math

class MiniLogReg:
    def __init__(self, weights=None, bias=0.0):
        self.w = weights or []
        self.b = bias

    def predict_proba(self, x):
        if not self.w:
            return 0.5
        z = self.b + sum(wi * xi for wi, xi in zip(self.w, x))
        z = max(-30.0, min(30.0, z))
        return 1.0 / (1.0 + math.exp(-z))


class IFRFabioAlgorithm(QCAlgorithm):
    def Initialize(self):
        self.SetStartDate(2024, 4, 1)
        self.SetEndDate(2024, 6, 30)
        self.SetCash(25_000)
        self.SetTimeZone("America/New_York")
        self.SetBrokerageModel(
            BrokerageName.QUANTCONNECT_BROKERAGE,
            AccountType.MARGIN
        )

        self.future = self.AddFuture(
            Futures.Indices.NASDAQ_100_E_MINI,
            Resolution.Tick
        )
        self.future.SetFilter(0, 60)
        self.contract = None

        # Parameters
        self.value_pct = 0.70
        self.lvn_pct = 0.25
        self.impact_k = 1.0
        self.ofi_gate = 5

        # v0.3: fixed-prior state filter. These are theory weights,
        # not fitted weights and not a claim of a trained Bayesian model.
        self.use_state_filter = True
        self.state_threshold = 0.50
        self.state_prior_log_odds = 0.0
        self.state_weights = {
            "ofi": 0.30,
            "change": 0.35,
            "flow": 0.30,
            "absorption": 0.25,
            "impact": 0.20,
            "book": 0.15,
            "excitation": 0.10,
            "location": 0.15
        }
        self.strong_k = 0.60
        self.zone_tol = 2.0
        self.target_r = 2.5
        self.be_at_1r = False
        self.max_trades = 2
        self.risk_dollars = 500
        self.dollar_per_point = 20
        self.max_contracts = 1
        self.enforce_risk_cap = True

        # Long-only baseline
        self.allow_shorts = False

        self.ml_weights = None
        self.model = MiniLogReg(self.ml_weights)

        # State
        self.vah = self.val = self.poc = None
        self.lvns = []
        self.profile = {}
        self.trades = deque(maxlen=30000)
        self.prev_trade_price = None
        self.avg_qty_sum = 0.0
        self.avg_qty_n = 0
        self.prev_quote = None
        self.ofi_window = deque(maxlen=30)
        self.ofi_trace = deque(maxlen=3)
        self.ret_window = deque(maxlen=120)
        self.prev_close = None
        self.cusum_up = 0.0
        self.cusum_dn = 0.0
        self.regime = 0
        self.current_sigma = 0.0002
        self.state_history = deque(maxlen=5000)
        self.pull_low = None
        self.enter_zone = False
        self.zone = None
        self.position = None
        self.pending_entry = None
        self.trades_today = 0
        self.last_bid = self.last_ask = None
        self.trade_date = None

        # Diagnostics
        self.diag = {
            "breakouts": 0,
            "zones": 0,
            "candidates": 0,
            "gate_passes": 0,
            "max_trade_blocks": 0,
            "risk_blocks": 0,
            "state_blocks": 0,
            "invalid_orders": 0,
            "orders": 0
        }
        self.diag_last_day = None

        self.Log("IFR Fabio v0.3 state-filter development comparison 2024-Q2")

    def OnOrderEvent(self, orderEvent):
        p = self.pending_entry

        if p is None or orderEvent.Symbol != p["symbol"]:
            return

        if orderEvent.Status == OrderStatus.Filled:
            fill = float(orderEvent.FillPrice)
            side = p["side"]
            stop = p["stop"]
            risk = abs(fill - stop)

            self.position = {
                "side": side,
                "entry": fill,
                "stop": stop,
                "target": fill + side * self.target_r * risk,
                "risk": risk
            }
            self.regime = 2
            self.trades_today += 1
            self.diag["orders"] += 1
            self.pending_entry = None

            f = dict(p["features"])
            f["fill"] = fill
            f["stop"] = stop
            f["target"] = self.position["target"]
            self.Log(
                "IFRFABIO {} {}".format(
                    "LONG" if side == 1 else "SHORT",
                    json.dumps(f)
                )
            )

        elif orderEvent.Status in (OrderStatus.Invalid, OrderStatus.Canceled):
            self.diag["invalid_orders"] += 1
            self.pending_entry = None
            self.regime = 0
            self.Log(
                "IFRFABIO ENTRY_NOT_FILLED status={} message={}".format(
                    orderEvent.Status, orderEvent.Message
                )
            )

    def OnData(self, slice):
        chain = slice.FuturesChains.get(self.future.Symbol)

        if chain is not None and chain.contracts:
            front = sorted(
                chain.contracts.values(),
                key=lambda c: c.expiry
            )[0]

            if front.symbol != self.contract:
                self.contract = front.symbol
                self.prev_quote = None
                self.ofi_window.clear()
                self.ofi_trace.clear()

                self.Consolidate(
                    self.contract,
                    timedelta(minutes=1),
                    TickType.TRADE,
                    self._on_bar
                )

                self.Debug(
                    f"IFRFABIO CONTRACT {self.Time} "
                    f"symbol={self.contract} expiry={front.expiry} "
                    f"profile_buckets={len(self.profile)} "
                    f"tape={len(self.trades)} "
                    f"trades_today={self.trades_today} "
                    f"regime={self.regime}"
                )

        if self.contract is None:
            return

        tick_key = None

        if slice.Ticks.ContainsKey(self.contract):
            tick_key = self.contract
        elif slice.Ticks.ContainsKey(self.future.Symbol):
            tick_key = self.future.Symbol

        if tick_key is None:
            return

        ticks = slice.Ticks[tick_key]

        if not getattr(self, "_dbg_ticks_seen", False):
            self._dbg_ticks_seen = True
            self.Debug(
                f"IFRFABIO TICKS {self.Time} "
                f"key={tick_key} count={len(ticks)}"
            )

        for t in ticks:
            if t.TickType == TickType.Quote:
                self._take_quote(t)
                continue

            if t.TickType != TickType.Trade:
                continue

            if not getattr(self, "_dbg_trade_seen", False):
                self._dbg_trade_seen = True
                self.Debug(
                    f"IFRFABIO TRADE {self.Time} "
                    f"price={t.LastPrice} qty={t.Quantity}"
                )

            self._take_trade(t)

    def _take_trade(self, t):
        tm = t.Time.time()

        if not (dt.time(9, 30) <= tm < dt.time(16, 0)):
            return

        qty = max(1, int(t.Quantity))

        if self.prev_trade_price is None:
            sgn = 1
        else:
            sgn = 1 if t.LastPrice >= self.prev_trade_price else -1

        self.prev_trade_price = t.LastPrice
        self.trades.append((t.Time, t.LastPrice, qty, sgn))
        self.avg_qty_sum += qty
        self.avg_qty_n += 1

        bucket = int(round(t.LastPrice))
        self.profile[bucket] = self.profile.get(bucket, 0) + qty

    def _take_quote(self, t):
        if self.contract is None or t.Symbol != self.contract:
            return

        raw_bid = t.BidPrice
        raw_bid_size = t.BidSize
        raw_ask = t.AskPrice
        raw_ask_size = t.AskSize

        has_bid = raw_bid > 0 and raw_bid_size > 0
        has_ask = raw_ask > 0 and raw_ask_size > 0

        if not has_bid and not has_ask:
            return

        if has_bid:
            self.last_bid = (raw_bid, raw_bid_size)

        if has_ask:
            self.last_ask = (raw_ask, raw_ask_size)

        if self.last_bid is None or self.last_ask is None:
            return

        bid, bid_size = self.last_bid
        ask, ask_size = self.last_ask

        input_side = (
            "both" if has_bid and has_ask
            else ("bid" if has_bid else "ask")
        )

        if not getattr(self, "_dbg_quote_seen", False):
            self._dbg_quote_seen = True
            self.Debug(
                f"IFRFABIO QUOTE {self.Time} "
                f"source=tick input={input_side} "
                f"symbol={t.Symbol} "
                f"bid={bid} bid_size={bid_size} "
                f"ask={ask} ask_size={ask_size}"
            )

        e = 0

        if self.prev_quote is not None:
            pb, pbs, pa, pas = self.prev_quote

            if bid > pb:
                e += 1
            elif bid < pb:
                e -= 1
            elif bid_size > pbs:
                e += 1
            elif bid_size < pbs:
                e -= 1

            if ask < pa:
                e += 1
            elif ask > pa:
                e -= 1
            elif ask_size < pas:
                e += 1
            elif ask_size > pas:
                e -= 1

            self.ofi_trace.append(
                f"time={t.Time} input={input_side} "
                f"prev_bid={pb} prev_bid_size={pbs} "
                f"prev_ask={pa} prev_ask_size={pas} "
                f"curr_bid={bid} curr_bid_size={bid_size} "
                f"curr_ask={ask} curr_ask_size={ask_size} e={e}"
            )

        self.prev_quote = (bid, bid_size, ask, ask_size)
        self.ofi_window.append(e)

    def _on_bar(self, tb):
        if self.contract is None or tb.Symbol != self.contract:
            return

        tm = tb.EndTime.time()
        bar_date = tb.EndTime.date()

        if self.trade_date != bar_date:
            self.trade_date = bar_date
            self.trades_today = 0
            self.regime = 0
            self.Log(
                f"DAILY_RESET {self.Time} "
                f"date={bar_date} trades=0"
            )

        if tm >= dt.time(16, 0):
            self._diag_day(tb)
            self._finalize_profile()
            self.regime = 0
            return

        if tm < dt.time(9, 30):
            return

        self._update_cusum(tb)

        if self.pending_entry is not None:
            return

        if self.position is not None:
            self._manage(tb)
            return

        if tm >= dt.time(15, 0):
            return

        if self.vah is None:
            return

        if self.regime == 0:
            if tb.Close > self.vah:
                self.regime = 1
                self.pull_low = tb.Low
                self.enter_zone = False
                self.zone = self._pick_zone(
                    long_side=True,
                    ref=tb.Close
                )
                self.diag["breakouts"] += 1

                if not getattr(self, "_dbg_breakout_seen", False):
                    self._dbg_breakout_seen = True
                    self.Debug(
                        f"IFRFABIO BREAKOUT {self.Time} "
                        f"side=1 zone={self.zone}"
                    )

            elif tb.Close < self.val and self.allow_shorts:
                self.regime = -1
                self.pull_low = tb.High
                self.enter_zone = False
                self.zone = self._pick_zone(
                    long_side=False,
                    ref=tb.Close
                )
                self.diag["breakouts"] += 1

                if not getattr(self, "_dbg_breakout_seen", False):
                    self._dbg_breakout_seen = True
                    self.Debug(
                        f"IFRFABIO BREAKOUT {self.Time} "
                        f"side=-1 zone={self.zone}"
                    )

            return

        if self.regime == 1:
            self.pull_low = min(self.pull_low, tb.Low)

            if (
                not self.enter_zone
                and tb.Low <= self.zone + self.zone_tol
            ):
                self.enter_zone = True
                self.diag["zones"] += 1

                if not getattr(self, "_dbg_zone_seen", False):
                    self._dbg_zone_seen = True
                    self.Debug(
                        f"IFRFABIO ZONE {self.Time} "
                        f"side=1 zone={self.zone}"
                    )

            if not self.enter_zone or tm < dt.time(9, 45):
                return

            rng = tb.High - tb.Low
            body = tb.Close - tb.Open

            if (
                rng <= 0
                or body < self.strong_k * rng
                or body <= 0
            ):
                return

            side = 1

        else:
            self.pull_low = max(self.pull_low, tb.High)

            if (
                not self.enter_zone
                and tb.High >= self.zone - self.zone_tol
            ):
                self.enter_zone = True
                self.diag["zones"] += 1

                if not getattr(self, "_dbg_zone_seen", False):
                    self._dbg_zone_seen = True
                    self.Debug(
                        f"IFRFABIO ZONE {self.Time} "
                        f"side=-1 zone={self.zone}"
                    )

            if not self.enter_zone or tm < dt.time(9, 45):
                return

            rng = tb.High - tb.Low
            body = tb.Open - tb.Close

            if (
                rng <= 0
                or body < self.strong_k * rng
                or body <= 0
            ):
                return

            side = -1

        f = self._features(tb, side)
        ofi = sum(self.ofi_window)
        ofi_window_len = len(self.ofi_window)
        ofi_nonzero = sum(
            1 for e in self.ofi_window if e != 0
        )
        self.diag["candidates"] += 1

        if not getattr(self, "_dbg_candidate_seen", False):
            self._dbg_candidate_seen = True
            self.Debug(
                f"IFRFABIO CANDIDATE {self.Time} "
                f"side={side} gate={self.ofi_gate} "
                f"window_len={ofi_window_len} "
                f"nonzero={ofi_nonzero} ofi_sum={ofi}"
            )

            for i, trace in enumerate(self.ofi_trace, start=1):
                self.Debug(
                    f"IFRFABIO OFITRACE {self.Time} "
                    f"event={i} {trace}"
                )

        ofi_pass = (
            ofi >= self.ofi_gate
            if side == 1
            else ofi <= -self.ofi_gate
        )

        if not ofi_pass:
            return

        self.diag["gate_passes"] += 1
        state_p, state_terms = self._state_probability(f, ofi, side)
        f["state_p"] = round(state_p, 6)
        f["state_terms"] = state_terms
        self.state_history.append({
            "time": str(tb.EndTime),
            "side": side,
            "state_p": state_p,
            "features": dict(f)
        })

        go = state_p >= self.state_threshold if self.use_state_filter else True

        if not go:
            self.diag["state_blocks"] += 1
            return

        if self.trades_today >= self.max_trades:
            self.diag["max_trade_blocks"] += 1
            return

        entry = tb.Close
        stop = (
            self.pull_low - 0.5
            if side == 1
            else self.pull_low + 0.5
        )
        risk = abs(entry - stop)

        if risk < 0.5:
            self.diag["risk_blocks"] += 1
            return

        target = entry + side * self.target_r * risk
        raw_qty = int(
            self.risk_dollars
            / (risk * self.dollar_per_point)
        )

        if self.enforce_risk_cap and raw_qty < 1:
            self.diag["risk_blocks"] += 1
            return

        qty = min(max(1, raw_qty), self.max_contracts)
        f["ofi"] = ofi
        f["qty"] = qty
        f["planned_risk_dollars"] = round(
            risk * self.dollar_per_point * qty, 2
        )

        # Set pending state before MarketOrder so synchronous fill events
        # are also handled correctly. Position state changes only on fill.
        self.pending_entry = {
            "symbol": self.contract,
            "side": side,
            "qty": qty,
            "signal_entry": entry,
            "stop": stop,
            "features": dict(f)
        }
        ticket = self.MarketOrder(self.contract, side * qty)

        if self.pending_entry is not None:
            self.pending_entry["ticket_id"] = ticket.OrderId

        self.Debug(
            f"IFRFABIO SUBMIT {self.Time} "
            f"side={side} qty={qty} entry={entry} "
            f"stop={stop} target={target} state_p={f['state_p']}"
        )

    def _features(self, tb, side):
        bid_size = self.last_bid[1] if self.last_bid else 1.0
        ask_size = self.last_ask[1] if self.last_ask else 1.0
        depth_ratio = ask_size / max(1e-9, bid_size)
        book_imbalance = (bid_size - ask_size) / max(
            1e-9, bid_size + ask_size
        )

        impact, absorption = self._impact(tb, side)
        signed_flow, excit = self._hawkes()

        dist = (
            (tb.Close - self.vah)
            / max(1e-9, self.vah - self.val)
        )

        if side == -1:
            dist = -dist

        directional_change = (
            self.cusum_up - self.cusum_dn
            if side == 1
            else self.cusum_dn - self.cusum_up
        ) / max(1e-9, self.current_sigma)

        directional_flow = side * signed_flow
        directional_book = side * book_imbalance
        ofi = sum(self.ofi_window)

        vec = [
            ofi,
            depth_ratio if side == 1 else 1.0 / max(1e-9, depth_ratio),
            absorption,
            impact,
            directional_flow,
            excit,
            directional_change,
            directional_book,
            dist,
            tb.EndTime.hour * 60 + tb.EndTime.minute
        ]

        return {
            "vec": vec,
            "absorption": round(absorption, 6),
            "impact_resid": round(impact, 6),
            "persist": round(directional_flow, 6),
            "excit": round(excit, 6),
            "change": round(directional_change, 6),
            "book": round(directional_book, 6),
            "dist": round(dist, 6),
            "depth": round(depth_ratio, 6)
        }

    def _state_probability(self, f, ofi, side):
        # Naive-Bayes-style log-odds pooling with fixed, explicit priors.
        # This activates every state coordinate without pretending that
        # the weights have already been learned from the 759-day tape.
        evidence = {
            "ofi": math.tanh(
                (side * ofi - self.ofi_gate) / max(1.0, self.ofi_gate)
            ),
            "change": math.tanh(f["change"] / 2.0),
            "flow": math.tanh(f["persist"] / 0.20),
            "absorption": math.tanh(f["absorption"] / 2.0),
            "impact": math.tanh(f["impact_resid"] / 2.0),
            "book": math.tanh(f["book"] * 4.0),
            "excitation": math.tanh(f["excit"] * 10.0),
            "location": math.tanh(f["dist"])
        }
        terms = {
            k: round(self.state_weights[k] * evidence[k], 6)
            for k in evidence
        }
        log_odds = self.state_prior_log_odds + sum(terms.values())
        log_odds = max(-30.0, min(30.0, log_odds))
        probability = 1.0 / (1.0 + math.exp(-log_odds))
        return probability, terms

    def _impact(self, tb, side):
        # Continuous, volatility-normalised response residual. No big-lot
        # trigger: every tape event contributes according to sqrt(size).
        if self.avg_qty_n == 0 or len(self.trades) < 200:
            return 0.0, 0.0

        avg_qty = self.avg_qty_sum / self.avg_qty_n
        now = tb.EndTime
        sigma_points = max(0.25, tb.Close * self.current_sigma)
        impact_num = impact_w = 0.0
        absorption_num = absorption_w = 0.0

        for tt, px, qty, sgn in self.trades:
            age = (now - tt).total_seconds()

            if not (180 <= age <= 420):
                continue

            size_scale = math.sqrt(qty / max(1e-9, avg_qty))
            expected = self.impact_k * sigma_points * size_scale
            directional_move = (tb.Close - px) * sgn
            residual = directional_move / sigma_points
            residual = max(-10.0, min(10.0, residual))

            if sgn == side:
                # Positive: followed-through more than sqrt(size) expects.
                r = residual - expected / sigma_points
                impact_num += size_scale * r
                impact_w += size_scale
            else:
                # Positive: opposing aggression failed to move price and
                # may indicate hidden liquidity absorbing that flow.
                r = expected / sigma_points - residual
                absorption_num += size_scale * r
                absorption_w += size_scale

        impact = impact_num / impact_w if impact_w else 0.0
        absorption = (
            absorption_num / absorption_w if absorption_w else 0.0
        )
        return impact, absorption

    def _hawkes(self):
        # Proxy only: signed flow persistence plus lag-one excitation.
        # A fitted Hawkes intensity/branching ratio is a later experiment.
        w = list(self.trades)[-200:]

        if len(w) < 50:
            return 0.0, 0.0

        sgn = [x[3] for x in w]
        tot = sum(x[2] for x in w)

        if tot == 0:
            return 0.0, 0.0

        signed_flow = sum(x[2] * x[3] for x in w) / tot
        m = sum(sgn) / len(sgn)
        num = sum(
            (sgn[i] - m) * (sgn[i - 1] - m)
            for i in range(1, len(sgn))
        )
        den = sum((s - m) ** 2 for s in sgn)
        excit = num / den if den else 0.0
        return signed_flow, excit

    def _update_cusum(self, tb):
        if self.prev_close is None:
            self.prev_close = tb.Close
            return

        r = tb.Close / self.prev_close - 1.0
        self.prev_close = tb.Close
        self.ret_window.append(r)
        sig = 0.0002

        if len(self.ret_window) > 20:
            mu = sum(self.ret_window) / len(self.ret_window)
            var = sum(
                (x - mu) ** 2 for x in self.ret_window
            ) / len(self.ret_window)
            sig = math.sqrt(var) + 1e-9

        self.current_sigma = sig

        self.cusum_up = max(
            0.0,
            self.cusum_up + r - 0.1 * sig
        )
        self.cusum_dn = max(
            0.0,
            self.cusum_dn - r - 0.1 * sig
        )

    def _pick_zone(self, long_side, ref):
        cands = [
            p for p in self.lvns
            if (p > self.vah if long_side else p < self.val)
        ]

        cands = [
            p for p in cands
            if (p < ref if long_side else p > ref)
        ]

        if not cands:
            return self.vah if long_side else self.val

        return min(cands) if long_side else max(cands)

    def _finalize_profile(self):
        if not self.profile:
            return

        tot = sum(self.profile.values())
        poc = max(self.profile, key=self.profile.get)
        pv = self.profile[poc]
        vah = val = poc
        acc = pv
        up = poc + 1
        dn = poc - 1

        while acc < self.value_pct * tot:
            vu = self.profile.get(up, 0)
            vd = self.profile.get(dn, 0)

            if vu >= vd and vu > 0:
                vah = up
                acc += vu
                up += 1
            elif vd > 0:
                val = dn
                acc += vd
                dn -= 1
            else:
                break

        self.vah = float(vah)
        self.val = float(val)
        self.poc = float(poc)

        self.lvns = sorted(
            bucket
            for bucket, volume in self.profile.items()
            if volume < self.lvn_pct * pv
            and volume < self.profile.get(bucket - 1, 0)
            and volume < self.profile.get(bucket + 1, 0)
        )

        self.profile = {}

        self.Log(
            "PROFILE vah={:.0f} val={:.0f} lvns={}".format(
                self.vah,
                self.val,
                len(self.lvns)
            )
        )

    def _diag_day(self, tb):
        day = tb.EndTime.date()

        if self.diag_last_day == day:
            return

        self.diag_last_day = day
        d = self.diag

        self.Log(
            "DIAG {} r={} t={} p={} "
            "B={} Z={} C={} G={} M={} R={} S={} I={} O={}".format(
                day,
                self.regime,
                self.trades_today,
                int(self.position is not None),
                d["breakouts"],
                d["zones"],
                d["candidates"],
                d["gate_passes"],
                d["max_trade_blocks"],
                d["risk_blocks"],
                d["state_blocks"],
                d["invalid_orders"],
                d["orders"]
            )
        )

    def _manage(self, tb):
        p = self.position

        if p["side"] == 1:
            hit_stop = tb.Low <= p["stop"]
            hit_tgt = tb.High >= p["target"]
        else:
            hit_stop = tb.High >= p["stop"]
            hit_tgt = tb.Low <= p["target"]

        if self.be_at_1r and p["stop"] != p["entry"]:
            moved = (
                (tb.Low - p["entry"]) / p["risk"]
                if p["side"] == 1
                else (p["entry"] - tb.High) / p["risk"]
            )

            if moved >= 1.0:
                p["stop"] = p["entry"]

        if hit_stop:
            self.Liquidate(symbol=self.contract, tag="stop")
            self.position = None
            self.regime = 0

        elif hit_tgt:
            self.Liquidate(symbol=self.contract, tag="target")
            self.position = None
            self.regime = 0

        elif tb.EndTime.time() >= dt.time(15, 55):
            self.Liquidate(symbol=self.contract, tag="time")
            self.position = None
            self.regime = 0
