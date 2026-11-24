"""Checks for the Pine-style smoothers and the TRSv549 order timing."""

from __future__ import annotations

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trsv549_backtest as bt


def _dates(n: int):
    start = date(2020, 1, 3)
    return [start + timedelta(days=7 * i) for i in range(n)]


class SmootherTests(unittest.TestCase):
    def test_ema_seeds_with_first_value(self):
        out = bt.ema(np.array([1.0, 2.0, 3.0, 4.0, 5.0]), 3)
        # alpha = 0.5
        expected = [1.0, 1.5, 2.25, 3.125, 4.0625]
        np.testing.assert_allclose(out, expected)

    def test_rma_seeds_with_sma(self):
        out = bt.rma(np.array([1.0, 2.0, 3.0, 4.0, 5.0]), 3)
        # SMA of the first 3 is 2, then Wilder.
        self.assertAlmostEqual(out[2], 2.0)
        self.assertTrue(np.isnan(out[0]) and np.isnan(out[1]))
        self.assertAlmostEqual(out[3], (1.0 / 3.0) * 4.0 + (2.0 / 3.0) * 2.0)
        self.assertAlmostEqual(out[4], (1.0 / 3.0) * 5.0 + (2.0 / 3.0) * out[3])

    def test_rsi_length_3(self):
        close = np.array([1.0, 2.0, 3.0, 2.0, 1.0, 2.0, 3.0])
        out = bt.rsi(close, 3)
        # Hand-worked Wilder RSI. See the gains/losses in the module notes.
        self.assertTrue(np.isnan(out[2]))
        self.assertAlmostEqual(out[3], 100.0 - 100.0 / 3.0, places=8)
        self.assertAlmostEqual(out[6], 100.0 - 100.0 / (1.0 + 61.0 / 20.0), places=8)

    def test_group_mean_is_na_if_any_vote_is_na(self):
        mean = bt.group_mean(
            [
                np.array([1.0, 1.0]),
                np.array([1.0, np.nan]),
            ]
        )
        self.assertAlmostEqual(mean[0], 1.0)
        self.assertTrue(np.isnan(mean[1]))

    def test_total_uses_oscillator_alone_before_the_ma_group(self):
        # Eighty rising bars: oscillators can print, SMA(200) cannot.
        n = 80
        close = np.linspace(100.0, 180.0, n)
        high = close + 1.0
        low = close - 1.0
        volume = np.full(n, 1_000_000.0)
        fields = bt.compute_ratings(high, low, close, volume)
        self.assertTrue(np.all(~np.isfinite(fields["rating_ma"])))
        finite = np.isfinite(fields["rating_osc"])
        self.assertTrue(finite.any())
        np.testing.assert_allclose(
            fields["rating_total"][finite],
            fields["rating_osc"][finite],
        )
        # Prefix causality.
        last = bt.compute_ratings(high[:50], low[:50], close[:50], volume[:50])
        if np.isfinite(fields["rating_total"][49]) or np.isfinite(last["rating_total"][-1]):
            self.assertAlmostEqual(fields["rating_total"][49], last["rating_total"][-1])

    def test_uptrend_ma_rating_is_positive_once_sma200_exists(self):
        n = 260
        close = np.linspace(50.0, 250.0, n)
        high = close + 0.5
        low = close - 0.5
        volume = np.full(n, 2_000_000.0)
        fields = bt.compute_ratings(high, low, close, volume)
        self.assertTrue(np.isfinite(fields["rating_ma"][-1]))
        self.assertGreater(fields["rating_ma"][-1], 0.8)
        self.assertGreaterEqual(fields["rating_total"][-1], -1.0)
        self.assertLessEqual(fields["rating_total"][-1], 1.0)


class StrategyTests(unittest.TestCase):
    def _run(self, rating, close, high=None, low=None, open_=None, atr=None, **kwargs):
        n = len(rating)
        close = np.asarray(close, dtype=float)
        if high is None:
            high = close + 1.0
        if low is None:
            low = close - 1.0
        if open_ is None:
            open_ = close.copy()
        if atr is None:
            atr = np.ones(n)
        return bt.simulate(
            np.asarray(open_, dtype=float),
            np.asarray(high, dtype=float),
            np.asarray(low, dtype=float),
            close,
            np.asarray(rating, dtype=float),
            np.asarray(atr, dtype=float),
            _dates(n),
            commission_pct=0.0,
            **kwargs,
        )

    def test_bound_is_strict_and_flat_is_required(self):
        rating = [0.50, -0.50, 0.51, -0.51]
        close = [100, 100, 100, 100]
        result = self._run(rating, close, exit_mode="Off", qty_pct=100)
        # +0.50 and -0.50 do not fire. +0.51 opens a long on bar 2.
        # Bar 3 at -0.51 flips that long and does not open the short on the same bar.
        sides = [e["side"] for e in result["entries"]]
        self.assertEqual(sides, ["long"])
        self.assertEqual(result["entries"][0]["i"], 2)
        self.assertEqual(result["trades"][0]["exit_reason"], "flip")
        self.assertEqual(result["trades"][0]["exit_i"], 3)

    def test_flip_does_not_reverse_same_bar_and_cooldown_is_three(self):
        # Bar 0 long. Bar 1 flips the long off. Bars 2-3 stay below -0.5 but the
        # cooldown (entered on bar 0) blocks a short until bar 3.
        rating = [0.9, -0.9, -0.9, -0.9, -0.9]
        close = [100, 100, 100, 100, 100]
        result = self._run(rating, close, exit_mode="Off", qty_pct=100, cooldown_bars=3)
        shorts = [e for e in result["entries"] if e["side"] == "short"]
        longs = [e for e in result["entries"] if e["side"] == "long"]
        self.assertEqual([e["i"] for e in longs], [0])
        self.assertEqual([e["i"] for e in shorts], [3])
        self.assertEqual(result["trades"][0]["exit_i"], 1)
        actions = {d["i"]: d["action"] for d in result["decisions"]}
        self.assertEqual(actions[1], "flip_close_long")
        self.assertEqual(actions[2], "cooldown")
        self.assertEqual(actions[3], "short_entry")

    def test_stop_is_not_armed_on_the_entry_bar_or_the_next_bar_range(self):
        # ATR = 1, so the long stop is 2 points under the entry and the target is 3 over.
        rating = [0.8, 0.8, 0.8, 0.2]
        # Bar 0: a 90 low must NOT stop a close entry at 100.
        # Bar 1: the bracket is armed at the close. A 130 high must NOT take profit;
        #         only the close is eligible, and the close is 100.
        # Bar 2: the full range is live. Low 97 hits the stop at 98.
        open_ = [100, 100, 100, 100]
        high = [110, 130, 100, 100]
        low = [90, 80, 97, 99]
        close = [100, 100, 99, 99]
        result = self._run(
            rating,
            close,
            high=high,
            low=low,
            open_=open_,
            atr=[1, 1, 1, 1],
            qty_pct=100,
            exit_mode="ATR",
            use_trail=True,
        )
        self.assertEqual(len(result["trades"]), 1)
        trade = result["trades"][0]
        self.assertEqual(trade["entry_i"], 0)
        self.assertEqual(trade["exit_i"], 2)
        self.assertAlmostEqual(trade["exit_price"], 98.0)
        self.assertEqual(trade["exit_reason"], "stop")
        # Cooldown from bar 0 blocks a re-entry on the stop bar (2 - 0 < 3).
        self.assertEqual(len(result["entries"]), 1)

    def test_target_uses_the_closer_extreme_first(self):
        rating = [0.8, 0.8, 0.8]
        # Bar 2 opens at 100, low is nearer than the high, then the high runs through the target at 103.
        open_ = [100, 100, 100]
        high = [100, 100, 104]
        low = [100, 100, 99.5]
        close = [100, 100, 103]
        result = self._run(
            rating,
            close,
            high=high,
            low=low,
            open_=open_,
            atr=[1, 1, 1],
            qty_pct=100,
            exit_mode="ATR",
            use_trail=False,
        )
        self.assertEqual(result["trades"][0]["exit_reason"], "target")
        self.assertAlmostEqual(result["trades"][0]["exit_price"], 103.0)
        self.assertEqual(result["trades"][0]["exit_i"], 2)

    def test_short_price_return_is_simple_return_on_entry(self):
        # Covering 100 at 80 is a 20% gain on the entry notional, not 25%.
        rating = [-0.8, 0.9]
        close = [100.0, 80.0]
        result = self._run(rating, close, exit_mode="Off", qty_pct=100, use_cooldown=False)
        trade = result["trades"][0]
        self.assertEqual(trade["side"], "short")
        self.assertAlmostEqual(trade["price_return"], 0.20)
        self.assertAlmostEqual(trade["pnl"], 100.0 * 20.0)

        losing = self._run([-0.8, 0.9], [100.0, 110.0], exit_mode="Off", qty_pct=100, use_cooldown=False)
        self.assertAlmostEqual(losing["trades"][0]["price_return"], -0.10)

    def test_path_drawdown_includes_weeks_without_a_bracket(self):
        # Exit mode Off never arms a stop, but a carried long still sees the low.
        rating = [0.8, 0.8]
        result = self._run(
            rating,
            close=[100.0, 100.0],
            open_=[100.0, 100.0],
            high=[100.0, 100.0],
            low=[100.0, 50.0],
            exit_mode="Off",
            qty_pct=100,
        )
        self.assertAlmostEqual(result["max_dd_close"], 0.0)
        self.assertAlmostEqual(result["max_dd_path"], -0.5)

    def test_percent_of_equity_and_commission(self):
        rating = [0.8]
        result = bt.simulate(
            np.array([100.0]),
            np.array([100.0]),
            np.array([100.0]),
            np.array([100.0]),
            np.array([0.8]),
            np.array([1.0]),
            _dates(1),
            qty_pct=25,
            commission_pct=0.05,
            initial_capital=10_000.0,
            exit_mode="Off",
        )
        # 25% of 10,000 at 100 is 25 shares. Fee is 0.05% of 2,500 = 1.25.
        self.assertAlmostEqual(result["equity"][-1], 10_000.0 - 1.25)


if __name__ == "__main__":
    unittest.main()
