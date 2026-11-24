#!/usr/bin/env python3
"""Historical backtest of TRSv549 on SPY weekly bars.

The Pine source of truth is tradingview/source/TRSv549.pine (strategy) and
tradingview/source/Risk_OnOff.pine (regime). This file reimplements the
TradingView TechnicalRating v3 stack those scripts import, then applies the
strategy defaults: rating "All", strong bound 0.50, cooldown 3, flip on,
exit mode ATR, 25% of equity, 0.05% commission, orders filled at bar close.

It is a research record of past prices. It is not a forecast or advice.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent

STRONG_BOUND = 0.50
COOLDOWN_BARS = 3
INITIAL_CAPITAL = 10_000.0
QTY_PCT = 25.0
COMMISSION_PCT = 0.05  # Pine strategy.commission.percent
ATR_LEN = 14
SL_MULT = 2.0
TP_MULT = 3.0
TRAIL_ACT_MULT = 2.5
TRAIL_OFF_MULT = 1.5

HORIZONS = (4, 13, 26)

CRISIS_WINDOWS = (
    ("2000-2002", "2000-01-01", "2002-12-31"),
    ("2008", "2008-01-01", "2008-12-31"),
    ("2020", "2020-01-01", "2020-12-31"),
    ("2022", "2022-01-01", "2022-12-31"),
)


# ---------------------------------------------------------------------------
# Pine-style indicators
# ---------------------------------------------------------------------------

def _rolling_apply(x: np.ndarray, n: int, reduce) -> np.ndarray:
    out = np.full(len(x), np.nan, dtype=float)
    if n <= 0 or len(x) < n:
        return out
    windows = np.lib.stride_tricks.sliding_window_view(np.asarray(x, dtype=float), n)
    finite = np.isfinite(windows).all(axis=1)
    reduced = reduce(windows)
    out[n - 1 :] = np.where(finite, reduced, np.nan)
    return out


def rolling_mean(x: np.ndarray, n: int) -> np.ndarray:
    return _rolling_apply(x, n, lambda w: w.mean(axis=1))


def rolling_max(x: np.ndarray, n: int) -> np.ndarray:
    return _rolling_apply(x, n, lambda w: w.max(axis=1))


def rolling_min(x: np.ndarray, n: int) -> np.ndarray:
    return _rolling_apply(x, n, lambda w: w.min(axis=1))


def rolling_sum(x: np.ndarray, n: int) -> np.ndarray:
    return _rolling_apply(x, n, lambda w: w.sum(axis=1))


def sma(x: np.ndarray, n: int) -> np.ndarray:
    return rolling_mean(x, n)


def wma(x: np.ndarray, n: int) -> np.ndarray:
    weights = np.arange(1, n + 1, dtype=float)
    denom = float(weights.sum())
    return _rolling_apply(x, n, lambda w: w @ weights / denom)


def ema(x: np.ndarray, n: int) -> np.ndarray:
    """Pine ta.ema: seed with the first finite value, alpha = 2/(n+1).

    pandas ewm(span=n, adjust=False) is that recurrence. A NaN later in the
    series resets it, which matches Pine and does not come up on SPY closes.
    """
    src = np.asarray(x, dtype=float)
    if len(src) == 0:
        return src.copy()
    return pd.Series(src).ewm(span=n, adjust=False).mean().to_numpy()


def rma(x: np.ndarray, n: int) -> np.ndarray:
    """Pine ta.rma: seed with the SMA of the first full finite window, then Wilder."""
    src = np.asarray(x, dtype=float)
    out = np.full(len(src), np.nan, dtype=float)
    if n <= 0 or len(src) < n:
        return out
    seed = None
    seed_value = None
    for i in range(n - 1, len(src)):
        window = src[i - n + 1 : i + 1]
        if np.all(np.isfinite(window)):
            seed = i
            seed_value = float(window.mean())
            break
    if seed is None:
        return out
    # ewm(adjust=False) seeds on the first finite sample. Plant the SMA there
    # and leave the raw values after it, which is Pine's recurrence.
    planted = src.copy()
    planted[:seed] = np.nan
    planted[seed] = seed_value
    smoothed = pd.Series(planted).ewm(alpha=1.0 / float(n), adjust=False).mean().to_numpy()
    out[seed:] = smoothed[seed:]
    return out


def shift(x: np.ndarray, k: int) -> np.ndarray:
    out = np.full(len(x), np.nan, dtype=float)
    if k < len(x):
        out[k:] = np.asarray(x, dtype=float)[:-k]
    return out


def hma(x: np.ndarray, n: int = 9) -> np.ndarray:
    """Hull MA. Half-length truncates (9 -> 4); sqrt length rounds (9 -> 3).

    TradingView's built-in ta.hma is not open source. Replications that match
    ta.hma(close, 9) use WMA(4) and WMA(3). If the built-in instead rounds the
    half-length to 5, only this one of the 15 MA votes changes, which moves the
    total rating by at most 1/30.
    """
    half = n // 2
    sqrt_n = int(math.floor(math.sqrt(n) + 0.5))
    raw = 2.0 * wma(x, half) - wma(x, n)
    return wma(raw, sqrt_n)


def vwma(close: np.ndarray, volume: np.ndarray, n: int) -> np.ndarray:
    denom = rolling_mean(volume, n)
    out = rolling_mean(close * volume, n) / denom
    out[~np.isfinite(out)] = np.nan
    return out


def true_range(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    tr = np.full(len(close), np.nan, dtype=float)
    if len(close) < 2:
        return tr
    hl = high[1:] - low[1:]
    hc = np.abs(high[1:] - close[:-1])
    lc = np.abs(low[1:] - close[:-1])
    tr[1:] = np.maximum(hl, np.maximum(hc, lc))
    return tr


def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, n: int = 14) -> np.ndarray:
    return rma(true_range(high, low, close), n)


def rsi(close: np.ndarray, n: int = 14) -> np.ndarray:
    delta = np.diff(close, prepend=np.nan)
    gain = np.where(np.isfinite(delta), np.maximum(delta, 0.0), np.nan)
    loss = np.where(np.isfinite(delta), np.maximum(-delta, 0.0), np.nan)
    avg_gain = rma(gain, n)
    avg_loss = rma(loss, n)
    out = np.full(len(close), np.nan, dtype=float)
    ok = np.isfinite(avg_gain) & np.isfinite(avg_loss)
    both_zero = ok & (avg_loss == 0.0) & (avg_gain == 0.0)
    loss_zero = ok & (avg_loss == 0.0) & (avg_gain > 0.0)
    normal = ok & (avg_loss > 0.0)
    out[both_zero] = 100.0
    out[loss_zero] = 100.0
    rs = np.zeros(len(close), dtype=float)
    rs[normal] = avg_gain[normal] / avg_loss[normal]
    out[normal] = 100.0 - (100.0 / (1.0 + rs[normal]))
    return out


def stoch_raw(source: np.ndarray, high: np.ndarray, low: np.ndarray, n: int) -> np.ndarray:
    hh = rolling_max(high, n)
    ll = rolling_min(low, n)
    span = hh - ll
    out = np.full(len(source), np.nan, dtype=float)
    ok = np.isfinite(span) & np.isfinite(source) & np.isfinite(hh) & np.isfinite(ll)
    nonzero = ok & (span != 0.0)
    flat = ok & (span == 0.0)
    out[nonzero] = 100.0 * (source[nonzero] - ll[nonzero]) / span[nonzero]
    out[flat] = 0.0
    return out


def cci_on_close(close: np.ndarray, n: int = 20) -> np.ndarray:
    """ta.cci(close, 20): mean deviation around the same window's SMA, not hlc3."""
    out = np.full(len(close), np.nan, dtype=float)
    if len(close) < n:
        return out
    windows = np.lib.stride_tricks.sliding_window_view(np.asarray(close, dtype=float), n)
    finite = np.isfinite(windows).all(axis=1)
    mean = windows.mean(axis=1)
    mad = np.abs(windows - mean[:, None]).mean(axis=1)
    ok = finite & (mad > 0.0)
    values = np.full(len(mean), np.nan, dtype=float)
    values[ok] = (windows[ok, -1] - mean[ok]) / (0.015 * mad[ok])
    out[n - 1 :] = values
    return out


def dmi(high: np.ndarray, low: np.ndarray, close: np.ndarray, n: int = 14):
    tr = true_range(high, low, close)
    plus_dm = np.full(len(close), np.nan, dtype=float)
    minus_dm = np.full(len(close), np.nan, dtype=float)
    if len(close) > 1:
        up = high[1:] - high[:-1]
        down = low[:-1] - low[1:]
        plus_dm[1:] = np.where((up > down) & (up > 0.0), up, 0.0)
        minus_dm[1:] = np.where((down > up) & (down > 0.0), down, 0.0)
    smooth_tr = rma(tr, n)
    smooth_plus = rma(plus_dm, n)
    smooth_minus = rma(minus_dm, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        di_p = 100.0 * smooth_plus / smooth_tr
        di_n = 100.0 * smooth_minus / smooth_tr
    di_p[~np.isfinite(di_p)] = np.nan
    di_n[~np.isfinite(di_n)] = np.nan
    denom = di_p + di_n
    dx = np.full(len(close), np.nan, dtype=float)
    ok = np.isfinite(denom) & (denom != 0.0)
    dx[ok] = 100.0 * np.abs(di_p[ok] - di_n[ok]) / denom[ok]
    zero = np.isfinite(denom) & (denom == 0.0)
    dx[zero] = 0.0
    adx = rma(dx, n)
    return di_p, di_n, adx


def macd_lines(close: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9):
    line = ema(close, fast) - ema(close, slow)
    sig = ema(line, signal)
    return line, sig


def awesome(high: np.ndarray, low: np.ndarray) -> np.ndarray:
    mid = (high + low) / 2.0
    return sma(mid, 5) - sma(mid, 34)


def williams_r(high: np.ndarray, low: np.ndarray, close: np.ndarray, n: int = 14) -> np.ndarray:
    hh = rolling_max(high, n)
    ll = rolling_min(low, n)
    span = hh - ll
    out = np.full(len(close), np.nan, dtype=float)
    ok = np.isfinite(span) & (span != 0.0)
    out[ok] = -100.0 * (hh[ok] - close[ok]) / span[ok]
    flat = np.isfinite(span) & (span == 0.0)
    out[flat] = 0.0
    return out


def ultimate(high: np.ndarray, low: np.ndarray, close: np.ndarray, fast: int = 7, mid: int = 14, slow: int = 28) -> np.ndarray:
    prev = shift(close, 1)
    lowest = np.minimum(low, prev)
    highest = np.maximum(high, prev)
    bp = close - lowest
    tr = highest - lowest
    # Bar 0 is nan because prev close is nan. rolling_sum already requires a finite window.

    def avg(n: int) -> np.ndarray:
        return rolling_sum(bp, n) / rolling_sum(tr, n)

    out = 100.0 * (4.0 * avg(fast) + 2.0 * avg(mid) + avg(slow)) / 7.0
    out[~np.isfinite(out)] = np.nan
    return out


def cond_rating(src: np.ndarray, bull: np.ndarray, bear: np.ndarray) -> np.ndarray:
    """Pine calcRating: na if src is na, else +1 / -1 / 0. Bull wins if both are true."""
    out = np.zeros(len(src), dtype=float)
    bull_b = np.asarray(bull, dtype=bool)
    bear_b = np.asarray(bear, dtype=bool)
    out[bear_b] = -1.0
    out[bull_b] = 1.0
    out[~np.isfinite(src)] = np.nan
    return out


def group_mean(parts: list[np.ndarray]) -> np.ndarray:
    """Pine array.avg: one na component makes the group na."""
    stack = np.vstack(parts)
    mean = np.mean(stack, axis=0)
    mean[~np.isfinite(stack).all(axis=0)] = np.nan
    return mean


def compute_ratings(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    volume: np.ndarray,
) -> dict[str, np.ndarray]:
    """TechnicalRating v3 calcRatingAll on one bar series.

    Returns rating_total, rating_ma, rating_osc, and atr. Total is the mean of
    the MA group and the oscillator group once both exist. Until the MA group
    is defined, total equals the oscillator group (the library's nz switch).
    """
    high = np.asarray(high, dtype=float)
    low = np.asarray(low, dtype=float)
    close = np.asarray(close, dtype=float)
    volume = np.asarray(volume, dtype=float)
    n = len(close)

    with np.errstate(divide="ignore", invalid="ignore"):
        ma_parts = []
        for length in (10, 20, 30, 50, 100, 200):
            ma_parts.append(np.sign(close - sma(close, length)))
        for length in (10, 20, 30, 50, 100, 200):
            ma_parts.append(np.sign(close - ema(close, length)))
        ma_parts.append(np.sign(close - hma(close, 9)))
        ma_parts.append(np.sign(close - vwma(close, volume, 20)))

        tenkan = (rolling_max(high, 9) + rolling_min(low, 9)) / 2.0
        kijun = (rolling_max(high, 26) + rolling_min(low, 26)) / 2.0
        span_a = (tenkan + kijun) / 2.0
        span_b = (rolling_max(high, 52) + rolling_min(low, 52)) / 2.0
        span_a_d = shift(span_a, 26)
        span_b_d = shift(span_b, 26)
        ich_bull = (span_a_d > span_b_d) & (kijun > span_a_d) & (tenkan > kijun) & (close > tenkan)
        ich_bear = (span_a_d < span_b_d) & (kijun < span_a_d) & (tenkan < kijun) & (close < tenkan)
        ma_parts.append(cond_rating(span_b, ich_bull, ich_bear))
        if len(ma_parts) != 15:
            raise RuntimeError(f"expected 15 MA components, got {len(ma_parts)}")
        rating_ma = group_mean(ma_parts)

        rsi_v = rsi(close, 14)
        rsi_prev = shift(rsi_v, 1)
        stoch_k = sma(stoch_raw(close, high, low, 14), 3)
        stoch_d = sma(stoch_k, 3)
        cci_v = cci_on_close(close, 20)
        di_p, di_n, adx_v = dmi(high, low, close, 14)
        ao_v = awesome(high, low)
        mom_v = close - shift(close, 10)
        macd_line, macd_sig = macd_lines(close)
        sr_raw = stoch_raw(rsi_v, rsi_v, rsi_v, 14)
        sr_k = sma(sr_raw, 3)
        sr_d = sma(sr_k, 3)
        wr_v = williams_r(high, low, close, 14)
        ema13 = ema(close, 13)
        ema50 = ema(close, 50)
        bull_power = high - ema13
        bear_power = low - ema13
        uo_v = ultimate(high, low, close)
        uptrend = close > ema50
        downtrend = close < ema50

        rsi_bull = (rsi_v < 30.0) & (rsi_prev < rsi_v)
        rsi_bear = (rsi_v > 70.0) & (rsi_prev > rsi_v)
        d_prev = shift(stoch_d, 1)
        stoch_bull = (stoch_k < 20.0) & (stoch_d < 20.0) & (stoch_k > stoch_d)
        stoch_bear = (stoch_k > 80.0) & (stoch_d > 80.0) & (stoch_k < stoch_d)
        cci_prev = shift(cci_v, 1)
        cci_bull = (cci_v < -100.0) & (cci_v > cci_prev)
        cci_bear = (cci_v > 100.0) & (cci_v < cci_prev)
        adx_prev = shift(adx_v, 1)
        # Library v3: BOTH sides require a rising ADX. The newer indicator help
        # page says the sell side needs a falling ADX. TRSv549 imports the library.
        adx_bull = (adx_v > 20.0) & (adx_v > adx_prev) & (di_p > di_n)
        adx_bear = (adx_v > 20.0) & (adx_v > adx_prev) & (di_p < di_n)
        ao_prev = shift(ao_v, 1)
        ao_prev2 = shift(ao_v, 2)
        ao_bull = ((ao_v > 0.0) & (ao_prev <= 0.0)) | (
            (ao_v > 0.0) & (ao_prev > 0.0) & (ao_v > ao_prev) & (ao_prev2 > ao_prev)
        )
        ao_bear = ((ao_v < 0.0) & (ao_prev >= 0.0)) | (
            (ao_v < 0.0) & (ao_prev < 0.0) & (ao_v < ao_prev) & (ao_prev2 < ao_prev)
        )
        mom_prev = shift(mom_v, 1)
        mom_bull = mom_v > mom_prev
        mom_bear = mom_v < mom_prev
        macd_bull = macd_line > macd_sig
        macd_bear = macd_line < macd_sig
        sr_bull = downtrend & (sr_k < 20.0) & (sr_d < 20.0) & (sr_k > sr_d)
        sr_bear = uptrend & (sr_k > 80.0) & (sr_d > 80.0) & (sr_k < sr_d)
        wr_prev = shift(wr_v, 1)
        wr_bull = (wr_v < -80.0) & (wr_v > wr_prev)
        wr_bear = (wr_v > -20.0) & (wr_v < wr_prev)
        bear_prev = shift(bear_power, 1)
        bull_prev = shift(bull_power, 1)
        bb_bull = uptrend & (bear_power < 0.0) & (bear_power > bear_prev)
        bb_bear = downtrend & (bull_power > 0.0) & (bull_power < bull_prev)
        uo_bull = uo_v > 70.0
        uo_bear = uo_v < 30.0

        osc_parts = [
            cond_rating(rsi_prev, rsi_bull, rsi_bear),
            cond_rating(d_prev, stoch_bull, stoch_bear),
            cond_rating(cci_prev, cci_bull, cci_bear),
            cond_rating(adx_v, adx_bull, adx_bear),
            cond_rating(ao_prev, ao_bull, ao_bear),
            cond_rating(mom_prev, mom_bull, mom_bear),
            cond_rating(macd_sig, macd_bull, macd_bear),
            cond_rating(ema50, sr_bull, sr_bear),
            cond_rating(wr_prev, wr_bull, wr_bear),
            cond_rating(ema50, bb_bull, bb_bear),
            cond_rating(uo_v, uo_bull, uo_bear),
        ]
        if len(osc_parts) != 11:
            raise RuntimeError(f"expected 11 oscillator components, got {len(osc_parts)}")
        rating_osc = group_mean(osc_parts)

    total = np.full(n, np.nan, dtype=float)
    ma_ok = np.isfinite(rating_ma)
    osc_ok = np.isfinite(rating_osc)
    both = ma_ok & osc_ok
    total[both] = (rating_ma[both] + rating_osc[both]) / 2.0
    total[ma_ok & ~osc_ok] = rating_ma[ma_ok & ~osc_ok]
    total[osc_ok & ~ma_ok] = rating_osc[osc_ok & ~ma_ok]
    return {
        "rating_total": total,
        "rating_ma": rating_ma,
        "rating_osc": rating_osc,
        "atr": atr(high, low, close, ATR_LEN),
    }


# ---------------------------------------------------------------------------
# Strategy simulator (TRSv549 defaults)
# ---------------------------------------------------------------------------

@dataclass
class Bracket:
    loss_dist: float
    profit_dist: float
    trail_act: float
    trail_off: float
    use_trail: bool
    trail_on: bool = False
    extreme: float | None = None
    trail_stop: float | None = None


def _new_bracket(atr_value: float, use_trail: bool) -> Bracket:
    return Bracket(
        loss_dist=SL_MULT * atr_value,
        profit_dist=TP_MULT * atr_value,
        trail_act=TRAIL_ACT_MULT * atr_value,
        trail_off=TRAIL_OFF_MULT * atr_value,
        use_trail=use_trail,
    )


def _refresh_bracket(bracket: Bracket, atr_value: float, direction: int) -> None:
    if not np.isfinite(atr_value) or atr_value <= 0.0:
        return
    bracket.loss_dist = SL_MULT * atr_value
    bracket.profit_dist = TP_MULT * atr_value
    if not bracket.use_trail:
        return
    bracket.trail_act = TRAIL_ACT_MULT * atr_value
    bracket.trail_off = TRAIL_OFF_MULT * atr_value
    if bracket.trail_on and bracket.extreme is not None:
        candidate = bracket.extreme - direction * bracket.trail_off
        if bracket.trail_stop is None:
            bracket.trail_stop = candidate
        elif direction > 0:
            bracket.trail_stop = max(bracket.trail_stop, candidate)
        else:
            bracket.trail_stop = min(bracket.trail_stop, candidate)


def _update_trail(bracket: Bracket, entry: float, price: float, direction: int) -> None:
    if not bracket.use_trail:
        return
    if (price - entry) * direction >= bracket.trail_act:
        bracket.trail_on = True
    if not bracket.trail_on:
        return
    if bracket.extreme is None:
        bracket.extreme = price
    elif direction > 0:
        bracket.extreme = max(bracket.extreme, price)
    else:
        bracket.extreme = min(bracket.extreme, price)
    candidate = bracket.extreme - direction * bracket.trail_off
    if bracket.trail_stop is None:
        bracket.trail_stop = candidate
    elif direction > 0:
        bracket.trail_stop = max(bracket.trail_stop, candidate)
    else:
        bracket.trail_stop = min(bracket.trail_stop, candidate)


def _levels(entry: float, bracket: Bracket, direction: int) -> tuple[float, float, bool]:
    fixed = entry - direction * bracket.loss_dist
    target = entry + direction * bracket.profit_dist
    stop = fixed
    trail_binds = False
    if bracket.trail_on and bracket.trail_stop is not None:
        if direction > 0 and bracket.trail_stop >= fixed:
            stop = bracket.trail_stop
            trail_binds = True
        elif direction < 0 and bracket.trail_stop <= fixed:
            stop = bracket.trail_stop
            trail_binds = True
    return stop, target, trail_binds


def _bar_path(open_: float, high: float, low: float, close: float) -> tuple[float, float, float, float]:
    """TV-style path: the extreme closer to the open is traded first.

    Ties (open exactly midway) take the low first, matching a strict `<`.
    """
    if (high - open_) < (open_ - low):
        return (open_, high, low, close)
    return (open_, low, high, close)


def _walk_exit(
    open_: float,
    high: float,
    low: float,
    close: float,
    entry: float,
    bracket: Bracket,
    direction: int,
    close_only: bool,
) -> tuple[float | None, str | None, list[float]]:
    """Return fill price, reason, and prices visited while still in the trade."""
    tol = 1e-9

    def beyond_stop(price: float, stop: float) -> bool:
        return (stop - price) * direction >= -tol

    def beyond_target(price: float, target: float) -> bool:
        return (price - target) * direction >= -tol

    if close_only:
        stop, target, trail_binds = _levels(entry, bracket, direction)
        if beyond_stop(close, stop):
            return close, ("trail" if trail_binds else "stop"), [close]
        if beyond_target(close, target):
            return close, "target", [close]
        _update_trail(bracket, entry, close, direction)
        return None, None, [close]

    points = _bar_path(open_, high, low, close)
    visited: list[float] = [points[0]]
    stop, target, trail_binds = _levels(entry, bracket, direction)
    if beyond_stop(points[0], stop):
        return points[0], ("trail" if trail_binds else "stop"), visited
    if beyond_target(points[0], target):
        return points[0], "target", visited
    _update_trail(bracket, entry, points[0], direction)

    prev = points[0]
    for price in points[1:]:
        stop, target, trail_binds = _levels(entry, bracket, direction)
        moving_favorable = (price - prev) * direction > 0.0
        if moving_favorable:
            if beyond_target(price, target):
                _update_trail(bracket, entry, target, direction)
                visited.append(target)
                return target, "target", visited
            _update_trail(bracket, entry, price, direction)
            visited.append(price)
        else:
            if beyond_stop(price, stop):
                visited.append(stop)
                return stop, ("trail" if trail_binds else "stop"), visited
            _update_trail(bracket, entry, price, direction)
            visited.append(price)
        prev = price
    return None, None, visited


def _mark(cash: float, shares: float, price: float) -> float:
    return cash + shares * price


def simulate(
    open_: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    rating: np.ndarray,
    atr_values: np.ndarray,
    dates: list,
    *,
    qty_pct: float = QTY_PCT,
    commission_pct: float = COMMISSION_PCT,
    initial_capital: float = INITIAL_CAPITAL,
    use_cooldown: bool = True,
    cooldown_bars: int = COOLDOWN_BARS,
    use_flip: bool = True,
    exit_mode: str = "ATR",
    use_trail: bool = True,
    strong_bound: float = STRONG_BOUND,
) -> dict:
    """Replay TRSv549 order timing.

    Market entries and flip closes fill at that week's close
    (process_orders_on_close). A stop/target is not placed on the entry bar,
    because the script still sees a flat position. The next bar arms the
    bracket and may fill it only at that bar's close. Later bars test the
    prior bar's bracket against the full high/low, then refresh it at the close.
    A flip does not open the opposite side on the same bar. A stop filled
    before the script runs does leave the strategy flat, so a new entry can
    fill at that same close once the cooldown allows it.
    """
    if exit_mode not in ("ATR", "Off"):
        raise ValueError(exit_mode)
    fee_rate = commission_pct / 100.0
    qty_frac = qty_pct / 100.0
    cash = float(initial_capital)
    shares = 0.0
    entry_price = np.nan
    entry_i = None
    entry_equity = np.nan
    entry_rating = np.nan
    last_entry_i = None
    bracket: Bracket | None = None

    equity = np.full(len(close), np.nan, dtype=float)
    position = np.zeros(len(close), dtype=int)  # sign at the close
    trades: list[dict] = []
    entries: list[dict] = []
    decisions: list[dict] = []

    peak_close = float(initial_capital)
    max_dd_close = 0.0
    max_dd_close_date = dates[0] if dates else None
    peak_path = float(initial_capital)
    max_dd_path = 0.0
    max_dd_path_date = dates[0] if dates else None

    def note_close_dd(i: int, eq: float) -> None:
        nonlocal peak_close, max_dd_close, max_dd_close_date, peak_path, max_dd_path, max_dd_path_date
        peak_close = max(peak_close, eq)
        dd = eq / peak_close - 1.0 if peak_close else 0.0
        if dd < max_dd_close:
            max_dd_close = dd
            max_dd_close_date = dates[i]
        peak_path = max(peak_path, eq)
        dd_path = eq / peak_path - 1.0 if peak_path else 0.0
        if dd_path < max_dd_path:
            max_dd_path = dd_path
            max_dd_path_date = dates[i]

    def note_path_dd(i: int, eq: float) -> None:
        nonlocal peak_path, max_dd_path, max_dd_path_date
        peak_path = max(peak_path, eq)
        dd = eq / peak_path - 1.0 if peak_path else 0.0
        if dd < max_dd_path:
            max_dd_path = dd
            max_dd_path_date = dates[i]

    def close_position(i: int, price: float, reason: str) -> None:
        nonlocal cash, shares, entry_price, entry_i, entry_equity, entry_rating, bracket
        if shares == 0.0:
            return
        qty = abs(shares)
        fee = fee_rate * qty * price
        side = "long" if shares > 0 else "short"
        if shares > 0:
            gross = (price - entry_price) * qty
            cash = cash + shares * price - fee
        else:
            gross = (entry_price - price) * qty
            cash = cash - qty * price - fee
        pnl = gross - fee - fee_rate * qty * entry_price
        # Simple return on entry notional: (exit - entry) / entry for a long,
        # (entry - exit) / entry for a short. Same sign as gross P&L.
        price_return = (price - entry_price) / entry_price if side == "long" else (entry_price - price) / entry_price
        trades.append(
            {
                "side": side,
                "entry_i": entry_i,
                "exit_i": i,
                "entry_date": dates[entry_i],
                "exit_date": dates[i],
                "entry_price": entry_price,
                "exit_price": price,
                "exit_reason": reason,
                "bars_held": i - entry_i,
                "price_return": price_return,
                "pnl": pnl,
                "pnl_pct_equity": pnl / entry_equity if entry_equity else np.nan,
                "rating_at_entry": entry_rating,
            }
        )
        shares = 0.0
        entry_price = np.nan
        entry_i = None
        entry_equity = np.nan
        entry_rating = np.nan
        bracket = None

    def open_position(i: int, price: float, direction: int, rating_value: float) -> None:
        nonlocal cash, shares, entry_price, entry_i, entry_equity, entry_rating, last_entry_i
        equity_now = _mark(cash, shares, price)
        notional = equity_now * qty_frac
        qty = notional / price
        fee = fee_rate * qty * price
        if direction > 0:
            cash = cash - qty * price - fee
            shares = qty
            side = "long"
        else:
            cash = cash + qty * price - fee
            shares = -qty
            side = "short"
        entry_price = price
        entry_i = i
        entry_equity = equity_now
        entry_rating = rating_value
        last_entry_i = i
        entries.append(
            {
                "side": side,
                "i": i,
                "date": dates[i],
                "price": price,
                "rating": rating_value,
            }
        )

    for i in range(len(close)):
        o = float(open_[i])
        h = float(high[i])
        l = float(low[i])
        c = float(close[i])
        score = float(rating[i]) if np.isfinite(rating[i]) else np.nan
        atr_i = float(atr_values[i]) if np.isfinite(atr_values[i]) else np.nan

        # 1. Fills of orders that already existed, using this bar's range.
        # A carried position with no live bracket (the arming week, or exit mode
        # Off) is still exposed to this week's open/high/low. Mark that path
        # here so the intraweek drawdown is not only the bars a stop can fill.
        carried_shares = shares
        carried_cash = cash
        walked_range = False
        if shares != 0.0 and bracket is not None:
            walked_range = True
            direction = 1 if shares > 0 else -1
            fill, reason, visited = _walk_exit(o, h, l, c, entry_price, bracket, direction, close_only=False)
            for price in visited:
                note_path_dd(i, _mark(cash, shares, price))
            if fill is not None:
                close_position(i, fill, reason)
                note_path_dd(i, cash)
        elif carried_shares != 0.0:
            for price in (o, h, l):
                note_path_dd(i, _mark(carried_cash, carried_shares, price))

        shares_at_script = shares
        cooldown_ok = (not use_cooldown) or last_entry_i is None or (i - last_entry_i) >= cooldown_bars
        flip = False
        entry_dir = 0
        if np.isfinite(score):
            if shares > 0 and use_flip and score < -strong_bound:
                flip = True
            elif shares < 0 and use_flip and score > strong_bound:
                flip = True
            elif shares == 0.0 and cooldown_ok:
                if score > strong_bound:
                    entry_dir = 1
                elif score < -strong_bound:
                    entry_dir = -1

        if np.isfinite(score) and score < -strong_bound:
            if entry_dir < 0:
                action = "short_entry"
            elif flip and shares_at_script > 0:
                action = "flip_close_long"
            elif shares_at_script < 0:
                action = "already_short"
            elif shares_at_script == 0.0 and not cooldown_ok:
                action = "cooldown"
            else:
                action = "other"
            pos_name = "long" if shares_at_script > 0 else "short" if shares_at_script < 0 else "flat"
            decisions.append(
                {
                    "i": i,
                    "date": dates[i],
                    "rating": score,
                    "position": pos_name,
                    "action": action,
                }
            )

        # 2. Script-time orders. The new bracket is visible to the close only.
        if shares != 0.0 and exit_mode == "ATR" and np.isfinite(atr_i) and not flip:
            direction = 1 if shares > 0 else -1
            if bracket is None:
                bracket = _new_bracket(atr_i, use_trail)
            else:
                _refresh_bracket(bracket, atr_i, direction)
            fill, reason, visited = _walk_exit(o, h, l, c, entry_price, bracket, direction, close_only=True)
            for price in visited:
                note_path_dd(i, _mark(cash, shares, price))
            if fill is not None:
                close_position(i, fill, reason)
                note_path_dd(i, cash)
        elif flip and shares != 0.0:
            close_position(i, c, "flip")
            note_path_dd(i, cash)

        if shares == 0.0 and entry_dir != 0 and np.isfinite(score):
            open_position(i, c, entry_dir, score)

        equity[i] = _mark(cash, shares, c)
        position[i] = int(np.sign(shares)) if shares != 0.0 else 0
        note_close_dd(i, equity[i])

    exposed = 0
    long_weeks = 0
    short_weeks = 0
    # A week is "in the market" when a position was carried into it.
    for i in range(len(close)):
        carried = shares_into_bar(position, i)
        if carried > 0:
            exposed += 1
            long_weeks += 1
        elif carried < 0:
            exposed += 1
            short_weeks += 1

    return {
        "equity": equity,
        "position": position,
        "trades": trades,
        "entries": entries,
        "decisions": decisions,
        "max_dd_close": max_dd_close,
        "max_dd_close_date": max_dd_close_date,
        "max_dd_path": max_dd_path,
        "max_dd_path_date": max_dd_path_date,
        "exposed_weeks": exposed,
        "long_weeks": long_weeks,
        "short_weeks": short_weeks,
        "open_side": "long" if shares > 0 else "short" if shares < 0 else "flat",
        "open_entry_date": dates[entry_i] if entry_i is not None else None,
        "open_entry_price": entry_price if entry_i is not None else None,
    }


def shares_into_bar(position_at_close: np.ndarray, i: int) -> int:
    """Position carried into bar i is the prior close, except bar 0 starts flat.

    `position` is the sign AFTER the close. Exposure during bar i is the sign
    after bar i-1, because entries fill at the close and do not earn bar i.
    Stops during bar i still mean the position was carried in. Using the prior
    close sign matches that: if we were in at the prior close, we entered bar i
    in a position (a same-bar stop still counts as exposed). A same-bar entry
    after a flat prior close does not.
    """
    if i == 0:
        return 0
    return int(position_at_close[i - 1])


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def _flatten_yf(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame = frame.rename(columns={c: str(c).strip() for c in frame.columns})
    needed = ["Open", "High", "Low", "Close", "Volume"]
    missing = [c for c in needed if c not in frame.columns]
    if missing:
        raise RuntimeError(f"download missing columns {missing}: {list(frame.columns)}")
    adj_col = "Adj Close" if "Adj Close" in frame.columns else None
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(frame.index).tz_localize(None),
            "open": pd.to_numeric(frame["Open"], errors="coerce"),
            "high": pd.to_numeric(frame["High"], errors="coerce"),
            "low": pd.to_numeric(frame["Low"], errors="coerce"),
            "close": pd.to_numeric(frame["Close"], errors="coerce"),
            "volume": pd.to_numeric(frame["Volume"], errors="coerce").fillna(0.0),
        }
    )
    if adj_col:
        out["adj_close"] = pd.to_numeric(frame[adj_col], errors="coerce")
        out.attrs["adjusted"] = True
    else:
        out["adj_close"] = out["close"]
        out.attrs["adjusted"] = False
    out = out.dropna(subset=["open", "high", "low", "close"]).sort_values("date")
    out = out.drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)
    return out


def download_spy() -> pd.DataFrame:
    last_error: Exception | None = None
    try:
        import yfinance as yf

        for attempt in range(3):
            try:
                raw = yf.download(
                    "SPY",
                    start="1993-01-01",
                    auto_adjust=False,
                    progress=False,
                    threads=False,
                )
                frame = _flatten_yf(raw)
                if len(frame) < 1000:
                    raise RuntimeError(f"yfinance returned only {len(frame)} rows")
                frame.attrs["source"] = "yfinance SPY auto_adjust=False"
                return frame
            except Exception as exc:  # noqa: BLE001 - try the next source
                last_error = exc
                time.sleep(2**attempt)
    except Exception as exc:  # noqa: BLE001
        last_error = exc

    url = "https://stooq.com/q/d/l/?s=spy.us&i=d"
    try:
        raw = pd.read_csv(url)
        raw = raw.rename(
            columns={"Date": "date", "Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"}
        )
        frame = pd.DataFrame(
            {
                "date": pd.to_datetime(raw["date"]),
                "open": pd.to_numeric(raw["open"], errors="coerce"),
                "high": pd.to_numeric(raw["high"], errors="coerce"),
                "low": pd.to_numeric(raw["low"], errors="coerce"),
                "close": pd.to_numeric(raw["close"], errors="coerce"),
                "volume": pd.to_numeric(raw["volume"], errors="coerce").fillna(0.0),
            }
        )
        frame["adj_close"] = frame["close"]
        frame.attrs["adjusted"] = False
        frame.attrs["source"] = "Stooq spy.us daily (no adjusted close; total return falls back to price)"
        frame = frame.dropna(subset=["open", "high", "low", "close"]).sort_values("date").reset_index(drop=True)
        if len(frame) < 1000:
            raise RuntimeError(f"Stooq returned only {len(frame)} rows")
        return frame
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"could not download SPY history ({last_error}; stooq: {exc})") from exc


def load_daily(cache: Path, refresh: bool) -> pd.DataFrame:
    if cache.exists() and not refresh:
        frame = pd.read_csv(cache, parse_dates=["date"])
        frame.attrs["source"] = "data/spy_daily.csv (Yahoo Finance SPY, unadjusted OHLC plus adjusted close)"
        frame.attrs["adjusted"] = not np.allclose(
            frame["adj_close"].to_numpy(dtype=float),
            frame["close"].to_numpy(dtype=float),
        )
        return frame
    frame = download_spy()
    cache.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(cache, index=False)
    return frame


def build_weekly(daily: pd.DataFrame) -> tuple[pd.DataFrame, list[pd.DataFrame]]:
    frame = daily.sort_values("date").copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.tz_localize(None)
    frame["week"] = frame["date"].dt.to_period("W-FRI")
    rows = []
    groups: list[pd.DataFrame] = []
    for _, group in frame.groupby("week", sort=True):
        group = group.sort_values("date")
        groups.append(group.reset_index(drop=True))
        rows.append(
            {
                "week_end": pd.Timestamp(group["date"].iloc[-1]).normalize(),
                "open": float(group["open"].iloc[0]),
                "high": float(group["high"].max()),
                "low": float(group["low"].min()),
                "close": float(group["close"].iloc[-1]),
                "volume": float(group["volume"].sum()),
                "adj_close": float(group["adj_close"].iloc[-1]),
                "n_days": int(len(group)),
            }
        )
    weekly = pd.DataFrame(rows)
    # The newest week is still forming when its last session is not a Friday.
    # A holiday Friday earlier in the file is not the last row, because the next
    # week is already there, so this only drops an unfinished current week.
    dropped_partial = False
    if len(weekly) and pd.Timestamp(weekly["week_end"].iloc[-1]).weekday() != 4:
        weekly = weekly.iloc[:-1].reset_index(drop=True)
        groups = groups[:-1]
        dropped_partial = True
    weekly.attrs["dropped_partial_week"] = dropped_partial
    return weekly, groups


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def cagr(start_equity: float, end_equity: float, start, end) -> float:
    days = (pd.Timestamp(end) - pd.Timestamp(start)).days
    if days <= 0 or start_equity <= 0 or end_equity <= 0:
        return float("nan")
    years = days / 365.25
    return (end_equity / start_equity) ** (1.0 / years) - 1.0


def max_drawdown(equity: np.ndarray) -> float:
    peak = np.maximum.accumulate(np.asarray(equity, dtype=float))
    dd = equity / peak - 1.0
    return float(dd.min()) if len(dd) else float("nan")


def forward_stats(values: np.ndarray, indices: list[int], horizons: tuple[int, ...] = HORIZONS) -> dict:
    out = {}
    for horizon in horizons:
        sample = []
        for i in indices:
            j = i + horizon
            if j < len(values) and np.isfinite(values[i]) and np.isfinite(values[j]) and values[i] != 0:
                sample.append(values[j] / values[i] - 1.0)
        arr = np.asarray(sample, dtype=float)
        if len(arr) == 0:
            out[horizon] = {"n": 0, "higher": np.nan, "mean": np.nan, "median": np.nan}
        else:
            out[horizon] = {
                "n": int(len(arr)),
                "higher": float(np.mean(arr > 0.0)),
                "mean": float(arr.mean()),
                "median": float(np.median(arr)),
            }
    return out


def fwd_at(values: np.ndarray, i: int, horizon: int) -> float:
    j = i + horizon
    if j >= len(values) or not np.isfinite(values[i]) or not np.isfinite(values[j]) or values[i] == 0:
        return float("nan")
    return float(values[j] / values[i] - 1.0)


def window_return(dates: list, values: np.ndarray, start: str, end: str) -> float:
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    before = [i for i, d in enumerate(dates) if pd.Timestamp(d) < start_ts]
    last = [i for i, d in enumerate(dates) if pd.Timestamp(d) <= end_ts]
    if not before or not last:
        return float("nan")
    a = values[before[-1]]
    b = values[last[-1]]
    if not np.isfinite(a) or not np.isfinite(b) or a == 0:
        return float("nan")
    return float(b / a - 1.0)


def risk_off_transitions(rating: np.ndarray, bound: float = STRONG_BOUND) -> np.ndarray:
    off = np.isfinite(rating) & (rating < -bound)
    prev = np.zeros(len(off), dtype=bool)
    prev[1:] = off[:-1]
    return off & ~prev


def midweek_study(weekly: pd.DataFrame, groups: list[pd.DataFrame], rating: np.ndarray) -> dict:
    """Daily snapshots of the in-progress weekly bar.

    For each week, each session except the last is turned into a synthetic
    weekly bar (week open, high/low/volume so far, that session's close) and
    the rating is recomputed on the completed prior weeks plus that bar. This
    is the forming bar TradingView would show on a daily close, not a true
    intraday tick.
    """
    high = weekly["high"].to_numpy(dtype=float)
    low = weekly["low"].to_numpy(dtype=float)
    close = weekly["close"].to_numpy(dtype=float)
    volume = weekly["volume"].to_numpy(dtype=float)
    unconfirmed = []
    dipped = 0
    dipped_and_confirmed = 0
    confirmed_weeks = 0
    confirmed_visible_earlier = 0
    confirmed_only_final = 0
    comparable = 0
    minima = []

    for i in range(1, len(weekly)):
        if not np.isfinite(rating[i]):
            continue
        days = groups[i]
        if len(days) < 2:
            continue
        comparable += 1
        if comparable % 250 == 0:
            print(f"  midweek week {i}/{len(weekly)}", flush=True)
        hist_h = high[:i]
        hist_l = low[:i]
        hist_c = close[:i]
        hist_v = volume[:i]
        saw_dip = False
        min_rating = np.inf
        for end in range(len(days) - 1):
            sub = days.iloc[: end + 1]
            synth_h = np.append(hist_h, float(sub["high"].max()))
            synth_l = np.append(hist_l, float(sub["low"].min()))
            synth_c = np.append(hist_c, float(sub["close"].iloc[-1]))
            synth_v = np.append(hist_v, float(sub["volume"].sum()))
            snap = compute_ratings(synth_h, synth_l, synth_c, synth_v)["rating_total"][-1]
            if np.isfinite(snap):
                min_rating = min(min_rating, float(snap))
                if snap < -STRONG_BOUND:
                    saw_dip = True
        final_off = bool(rating[i] < -STRONG_BOUND)
        if final_off:
            confirmed_weeks += 1
            if saw_dip:
                confirmed_visible_earlier += 1
            else:
                confirmed_only_final += 1
        if saw_dip:
            dipped += 1
            if final_off:
                dipped_and_confirmed += 1
            else:
                unconfirmed.append(
                    {
                        "date": pd.Timestamp(weekly["week_end"].iloc[i]).date().isoformat(),
                        "min_midweek": None if not np.isfinite(min_rating) else float(min_rating),
                        "close_rating": float(rating[i]),
                    }
                )
                minima.append(float(min_rating) if np.isfinite(min_rating) else np.nan)
    return {
        "comparable_weeks": comparable,
        "dipped": dipped,
        "dipped_and_confirmed": dipped_and_confirmed,
        "unconfirmed": unconfirmed,
        "unconfirmed_rate_of_dips": (len(unconfirmed) / dipped) if dipped else float("nan"),
        "confirmed_weeks": confirmed_weeks,
        "confirmed_visible_earlier": confirmed_visible_earlier,
        "confirmed_only_final": confirmed_only_final,
        "median_unconfirmed_min": float(np.nanmedian(minima)) if minima else float("nan"),
    }


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def fmt_pct(value, signed: bool = True, digits: int = 1) -> str:
    if value is None or not np.isfinite(value):
        return "—"
    number = value * 100.0
    if signed:
        return f"{number:+.{digits}f}%"
    return f"{number:.{digits}f}%"


def fmt_num(value, digits: int = 2) -> str:
    if value is None or not np.isfinite(value):
        return "—"
    return f"{value:.{digits}f}"


def fmt_money(value) -> str:
    if value is None or not np.isfinite(value):
        return "—"
    return f"${value:,.0f}"


def fmt_date(value) -> str:
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "—"
    return pd.Timestamp(value).date().isoformat()


def buy_hold_equity(prices: np.ndarray, initial: float = INITIAL_CAPITAL) -> np.ndarray:
    out = np.full(len(prices), np.nan, dtype=float)
    if len(prices) == 0 or not np.isfinite(prices[0]) or prices[0] == 0:
        return out
    out[:] = initial * prices / prices[0]
    return out


def run_variant(weekly: pd.DataFrame, **kwargs) -> dict:
    dates = [pd.Timestamp(d).date() for d in weekly["week_end"]]
    return simulate(
        weekly["open"].to_numpy(dtype=float),
        weekly["high"].to_numpy(dtype=float),
        weekly["low"].to_numpy(dtype=float),
        weekly["close"].to_numpy(dtype=float),
        weekly["rating_total"].to_numpy(dtype=float),
        weekly["atr"].to_numpy(dtype=float),
        dates,
        **kwargs,
    )


def variant_row(name: str, result: dict, dates: list, n_weeks: int) -> dict:
    equity = result["equity"]
    finite = np.isfinite(equity)
    end_eq = float(equity[finite][-1])
    return {
        "name": name,
        "cagr": cagr(INITIAL_CAPITAL, end_eq, dates[0], dates[-1]),
        "max_dd": result["max_dd_close"],
        "max_dd_path": result["max_dd_path"],
        "max_dd_date": result["max_dd_close_date"],
        "end": end_eq,
        "time": result["exposed_weeks"] / n_weeks if n_weeks else float("nan"),
        "long_weeks": result["long_weeks"],
        "short_weeks": result["short_weeks"],
        "trades": len(result["trades"]),
        "open_side": result["open_side"],
        "wins": sum(1 for t in result["trades"] if t["pnl"] > 0),
    }


def save_chart(path: Path, dates: list, series: dict[str, np.ndarray]) -> None:
    fig, ax = plt.subplots(figsize=(11.2, 6.4))
    x = [pd.Timestamp(d) for d in dates]
    colors = {
        "Buy & hold, total return": "#111827",
        "Buy & hold, price only": "#9CA3AF",
        "TRSv549 default (25% equity, ATR exits)": "#0F766E",
        "Sensitivity: 100% equity, ATR exits": "#1D4ED8",
        "Sensitivity: 100% equity, exit mode Off": "#9F1239",
    }
    styles = {
        "Buy & hold, price only": {"lw": 1.2, "ls": "--"},
        "Sensitivity: 100% equity, ATR exits": {"lw": 1.4, "ls": "-"},
        "Sensitivity: 100% equity, exit mode Off": {"lw": 1.2, "ls": ":"},
    }
    for label, equity in series.items():
        rebased = equity / INITIAL_CAPITAL
        style = styles.get(label, {"lw": 1.8, "ls": "-"})
        ax.plot(x, rebased, label=label, color=colors.get(label, "#334155"), **style)
    for name, start, end in CRISIS_WINDOWS:
        ax.axvspan(pd.Timestamp(start), pd.Timestamp(end), color="#9F1239", alpha=0.06, lw=0)
    ax.set_yscale("log")
    ax.set_ylabel("Growth of $1 (log scale)")
    ax.set_title("TRSv549 on SPY weekly, versus buy and hold")
    ax.xaxis.set_major_locator(mdates.YearLocator(5))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(True, which="major", axis="y", alpha=0.3)
    ax.legend(loc="upper left", frameon=True, fontsize=8, framealpha=0.92, edgecolor="#E5E7EB")
    ax.axhline(1.0, color="#CBD5E1", lw=0.8)
    fig.text(
        0.01,
        0.01,
        "Shaded bands: 2000–02, 2008, 2020, 2022. Week-end equity. Historical simulation, not a forecast.",
        fontsize=8,
        color="#475569",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=140)
    plt.close(fig)


def decision_counts(decisions: list[dict]) -> dict[str, int]:
    counts = {"short_entry": 0, "flip_close_long": 0, "already_short": 0, "cooldown": 0, "other": 0}
    for row in decisions:
        counts[row["action"]] = counts.get(row["action"], 0) + 1
    return counts


def render_report(ctx: dict) -> str:
    dates = ctx["dates"]
    rating = ctx["rating"]
    rating_ma = ctx["rating_ma"]
    adjusted = ctx["adjusted"]
    source = ctx["source"]
    default = ctx["default"]
    full = ctx["full"]
    off = ctx["exit_off"]
    rows = ctx["rows"]
    sells = ctx["sells"]
    risk = ctx["risk_rows"]
    mid = ctx["mid"]
    counts = decision_counts(default["decisions"])
    n_off_weeks = int(np.sum(np.isfinite(rating) & (rating < -STRONG_BOUND)))
    ma_start = next((dates[i] for i in range(len(dates)) if np.isfinite(rating_ma[i])), None)
    ma_start_s = fmt_date(ma_start)
    sells_before_ma = sum(1 for s in sells if ma_start_s != "—" and s["date"] < ma_start_s)
    risk_before_ma = sum(1 for s in risk if ma_start_s != "—" and s["date"] < ma_start_s)
    exit_reasons: dict[str, int] = {}
    for trade in default["trades"]:
        exit_reasons[trade["exit_reason"]] = exit_reasons.get(trade["exit_reason"], 0) + 1
    reason_txt = ", ".join(f"{k} {v}" for k, v in sorted(exit_reasons.items())) or "none"

    lines: list[str] = []
    lines.append("# TRSv549 on SPY weekly — historical backtest")
    lines.append("")
    lines.append(
        "This is a historical simulation of [`tradingview/source/TRSv549.pine`](../tradingview/source/TRSv549.pine) "
        "and the Risk OFF state in [`tradingview/source/Risk_OnOff.pine`](../tradingview/source/Risk_OnOff.pine), "
        "on SPY weekly bars. It records what those rules did on past prices. "
        "It is not a forecast, a recommendation, or investment advice."
    )
    lines.append("")
    lines.append("## Where the Pine code differs from the short description")
    lines.append("")
    lines.append(
        "The request described a weekly SELL below −0.50 when flat, with a 3-bar cooldown, "
        "confirmed at the bar close, and Risk OFF on that same condition. "
        "Several of those details do not match the scripts. The code was followed."
    )
    lines.append("")
    lines.append(
        "1. **A SELL is a short entry, not an exit to cash.** `shortSignal` calls `strategy.entry(\"Short\", ...)`. "
        "The same script opens a long when the rating is above +0.50. Both sides are enabled "
        "(`Use_Only_Buy` and `Use_Only_Sell` default to false)."
    )
    lines.append(
        "2. **The default exit is an ATR bracket, not “hold until the rating recovers.”** "
        "`exitMode` defaults to `\"ATR\"`: stop 2×ATR(14), target 3×ATR(14), trailing stop on, "
        "activation 2.5×ATR, trail offset 1.5×ATR. A trade can close while the rating is still past the bound. "
        "The cooldown counts from the last entry, so a stop-out can be re-entered after 3 bars."
    )
    lines.append(
        "3. **A flip close does not reverse in the same week.** `Use_Flip` closes a long when the rating "
        "is below −0.50 and closes a short when it is above +0.50. Entries require a flat position. "
        "`calc_on_order_fills` is left false, so the script still sees the old position on the flip bar "
        "and the opposite entry waits for a later bar."
    )
    lines.append(
        "4. **Risk OFF is not a strategy SELL.** In `Risk_OnOff.pine`, Risk OFF is only `score < -0.50`. "
        "There is no flat check and no cooldown. The alert fires on the first week of a Risk OFF stretch "
        "(`riskOff and not riskOff[1]`). A strategy short fires only when the account is flat, the cooldown "
        "has elapsed, and the rating is still below −0.50."
    )
    lines.append(
        "5. **The HMA trend filter is off.** `Use_TrendFilter` defaults to false. The length-14 HMA is plotted and ignored."
    )
    lines.append(
        "6. **Size, costs, and the bound.** Orders are 25% of equity. Commission is 0.05% of notional per fill. "
        "Initial capital is $10,000. Pyramiding is 0. The bound is strict: the rating must be below −0.50, not equal to it. "
        "`process_orders_on_close` is true and `calc_on_every_tick` is false, so entries and flip closes fill at the weekly close."
    )
    lines.append("")
    lines.append(
        f"On this sample the rating finished a week below −0.50 on **{n_off_weeks}** weeks. "
        f"Of those, **{counts.get('short_entry', 0)}** opened a strategy short, "
        f"**{counts.get('already_short', 0)}** were already short, "
        f"**{counts.get('flip_close_long', 0)}** closed an existing long (the short, if it came, waited), "
        f"**{counts.get('cooldown', 0)}** were flat but blocked by the 3-bar cooldown, "
        f"and **{counts.get('other', 0)}** fell in none of those buckets. "
        "A long was never still open on a week that closed below −0.50: the ATR bracket had already flattened it. "
        "That is why the flip-a-long count is zero. Only one trade in the default run exited by flip, and it was a short closed by a rating above +0.50."
    )
    lines.append("")
    lines.append(
        f"The rating is above +0.50 on **{ctx['weeks_above']}** weeks and below −0.50 on **{n_off_weeks}**. "
        f"The default book is nevertheless long for **{default['long_weeks']}** weeks. "
        "A long is not closed when the rating falls back through +0.50. It stays open until the ATR bracket fills or the rating crosses below −0.50. "
        f"The lowest weekly close of the total rating in the test window is **{fmt_num(ctx['rating_min'])}** "
        f"and the highest is **{fmt_num(ctx['rating_max'])}**. "
        "A full MA sell (−1) averaged with a neutral oscillator group is exactly −0.50, and the bound is strict, so that week is not a SELL. "
        "Several oscillators only vote at an extreme (RSI sells only above 70 and falling; below 30 and rising is a buy). "
        "The total therefore spends a lot of downtrends just above the line."
    )
    lines.append("")
    lines.append("## Rating formula, and what was approximated")
    lines.append("")
    lines.append(
        "TRSv549 calls `TradingView/TechnicalRating/3` `calcRatingAll()` with the input "
        "`Rating is based on = All`. That total is the average of two group averages. "
        "Each component votes +1, 0, or −1. The MA group is 15 votes: SMA and EMA at 10, 20, 30, 50, 100, and 200, "
        "Hull MA 9, VWMA 20, and Ichimoku (9, 26, 52). The oscillator group is 11 votes: RSI 14, Stochastic 14/3/3, "
        "CCI 20, ADX/DMI 14, Awesome Oscillator, Momentum 10, MACD 12/26/9, Stochastic RSI 14/14/3/3, "
        "Williams %R 14, Bull Bear Power, and Ultimate Oscillator 7/14/28. "
        "The published conditions are the TradingView help-center rules (RSI buy only below 30 and rising, "
        "and the matching rules for the other oscillators). Moving-average votes are +1 when close is above the average."
    )
    lines.append("")
    lines.append("Places this Python port can differ from a TradingView server run:")
    lines.append("")
    lines.append(
        "- **ADX sell side.** The v3 library requires a *rising* ADX for both the buy and the sell vote "
        "(`adx > 20 and adx > adx[1]`). The screener help page says the same. The newer Technical Ratings "
        "*indicator* help page says the sell side needs a *falling* ADX. This backtest follows the library the strategy imports."
    )
    lines.append(
        "- **Ichimoku uses the displaced cloud.** The library compares `lead1[26]` and `lead2[26]` (the spans shifted 26 bars), "
        "not the unshifted values. The help page does not mention the shift. The library was followed."
    )
    lines.append(
        "- **CCI is on close.** The library calls `ta.cci(close, 20)`. The bare `ta.cci` default source is hlc3. Close was used."
    )
    lines.append(
        "- **Bull/Bear Power uses EMA(13).** Power is `high - ema(close, 13)` and `low - ema(close, 13)`. "
        "The trend test inside that one component is close versus EMA(50). A library overview page mentions period 50 for Bull Bear Power; the v3 source uses 13 for the power and 50 for the trend test."
    )
    lines.append(
        "- **Hull MA(9).** Half-length is truncated to 4 and the final WMA length is 3, which is the form that public replications of `ta.hma(close, 9)` use. "
        "If TradingView's built-in rounds the half-length to 5 instead, only 1 of 15 MA votes changes, so the total rating can move by at most 1/30."
    )
    lines.append(
        "- **Missing components blank the group.** Pine `array.avg` was treated as `na` if any vote is `na`. "
        "SMA(200) is the last MA to start. Until the MA group exists, the library sets the total rating equal to the oscillator group alone (it does not divide by 2). This port does that too. "
        f"The MA group first becomes available on **{ma_start_s}**. "
        f"**{sells_before_ma}** strategy shorts and **{risk_before_ma}** Risk OFF transitions fall before that date and are oscillator-only ratings."
    )
    lines.append(
        "- **Smoothing.** EMAs seed with the first close, as Pine does, not with an SMA. RSI, ATR, and ADX use Wilder's RMA seeded by an SMA. "
        "The EMA seed is negligible for later decades and matters in the early years."
    )
    lines.append(
        "- **No tick-level match.** Nothing here was exported from TradingView's servers. Session boundaries, a revised print, or a one-tick difference in a vote can move a rating that sits near −0.50 across the bound."
    )
    lines.append("")
    lines.append("## Data and accounting")
    lines.append("")
    lines.append(
        f"Daily bars: **{ctx['daily_rows']}** SPY sessions from **{ctx['daily_start']}** to **{ctx['daily_end']}**, source `{source}`. "
        "Weekly bars are Monday–Friday groups of those sessions (pandas `W-FRI`), dated on the last session of the week, which is when a weekly close confirms. "
        f"That produces **{ctx['n_all_weeks']}** weekly bars from **{ctx['all_start']}** through **{ctx['all_end']}**, "
        f"and **{ctx['n_weeks']}** weeks in the test window once a rating exists "
        f"(**{fmt_date(dates[0])}** to **{fmt_date(dates[-1])}**)."
        + (
            " The newest week in the download did not end on a Friday, so it was left out; that bar had not confirmed."
            if ctx["dropped_partial"]
            else ""
        )
    )
    lines.append("")
    lines.append(
        "Ratings, ATR, and fills use **unadjusted OHLC**. SPY has not split; Yahoo's unadjusted prices match a default TradingView chart, which is not dividend-adjusted. "
        + (
            "Forward returns (“what SPY did N weeks later”) and the total-return buy-and-hold use **adjusted closes**, so dividends are included. "
            if adjusted
            else "Adjusted closes were not available from the vendor, so every return below is a price return. "
        )
        + "The strategy equity itself is marked on unadjusted fills and does **not** add dividends, borrow fees, or cash interest. "
        "That is the TradingView strategy-tester convention on an unadjusted chart. "
        "Buy and hold is shown both ways: price only (the same prices the strategy trades) and, when adjusted closes exist, total return (what a holder of SPY was paid)."
    )
    lines.append("")
    lines.append(
        "Fill assumptions, stated because they are not unique: if one weekly bar trades through both the stop and the target, "
        "the extreme closer to the open is assumed to have happened first. An open exactly midway takes the low first. "
        "The bracket is first armed on the week *after* entry; on that week only the close can fill it. "
        "The following weeks test the prior close's bracket against the high and low. "
        "There is no slippage. Shares can be fractional. A short is modeled as cash proceeds and a later buy-to-cover, with no financing cost. "
        "Commission is 0.05% of notional on the entry fill and again on the exit fill."
    )
    lines.append("")
    lines.append(
        "Time in market is the share of test-window weeks that began with a position already open, so that week's range was actually traded. "
        "An entry at Friday's close starts counting the following week. "
        "CAGR compounds terminal equity from the $10,000 start over the calendar span of the test window (days / 365.25). "
        "Max drawdown is the largest peak-to-trough decline of week-end equity. A second figure also marks open/high/low while a position is on, which is closer to an intrabar drawdown and is still only a weekly OHLC path."
    )
    lines.append("")
    lines.append("## Results")
    lines.append("")
    lines.append(
        "The default row is the script as written. The next two rows change an input on purpose: "
        "position size 100% instead of 25%, and exit mode Off (no ATR bracket; positions close only on the opposite strong bound) at 100% of equity. "
        "They are there so the 25% cash weight and the ATR stops are visible separately from the rating. They are not the script defaults."
    )
    lines.append("")
    lines.append("| Run | CAGR | Max DD (week-end) | Max DD (with intraweek marks) | Ending equity | Time in market | Closed trades |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in rows:
        lines.append(
            f"| {row['name']} | {fmt_pct(row['cagr'])} | {fmt_pct(row['max_dd'])} | "
            f"{fmt_pct(row['max_dd_path']) if np.isfinite(row['max_dd_path']) else '—'} | "
            f"{fmt_money(row['end'])} | {fmt_pct(row['time'], signed=False)} | {row['trades']} |"
        )
    lines.append("")
    lines.append(
        f"Default-run week-end drawdown bottomed on **{fmt_date(default['max_dd_close_date'])}**. "
        f"Path drawdown bottomed on **{fmt_date(default['max_dd_path_date'])}**. "
        f"Closed trades by exit reason: {reason_txt}. "
        f"Of {len(default['trades'])} closed trades, {sum(1 for t in default['trades'] if t['pnl'] > 0)} had positive net P&L after commission. "
        f"Weeks carried long: {default['long_weeks']}. Weeks carried short: {default['short_weeks']}. "
        f"Position still open at the last week: **{default['open_side']}**"
        + (
            f", entered {fmt_date(default['open_entry_date'])} at {default['open_entry_price']:.2f}."
            if default["open_side"] != "flat"
            else "."
        )
    )
    lines.append("")
    lines.append(
        "A 25% position in a market that rose for most of the sample spends most of its capital in cash, "
        "so its CAGR is not a like-for-like read of the signal against a fully invested buy and hold. "
        "The 100% rows are the comparison that isolates the signal and the exit rule. "
        "Price-only buy and hold is the comparison that uses the same unadjusted prices as the fills. "
        "Total-return buy and hold is higher by about the dividends the strategy equity never receives."
    )
    lines.append("")
    lines.append("![Equity curves](equity_curves.png)")
    lines.append("")
    lines.append("### What followed a SELL, and what followed Risk OFF")
    lines.append("")
    lines.append(
        "A “higher price” is an adjusted close above the signal week's adjusted close, 4, 13, or 26 **weekly bars** later "
        "(not 28 calendar days). That is the false-alarm rate asked for: the signal fired, and SPY was higher at that horizon. "
        "It ignores the ATR stop. The trade column further down is the strategy's own short, which may have been stopped out first. "
        "Horizons that run off the end of the sample are left out of the rate."
    )
    lines.append("")
    lines.append("| Signal | Horizon | Signals with a later bar | Followed by a higher adjusted close | Mean forward total return | Median |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for label, stats in (("Strategy short entry", ctx["sell_fwd_adj"]), ("Risk OFF transition", ctx["risk_fwd_adj"])):
        for horizon in HORIZONS:
            item = stats[horizon]
            lines.append(
                f"| {label} | {horizon}w | {item['n']} | {fmt_pct(item['higher'], signed=False)} | "
                f"{fmt_pct(item['mean'])} | {fmt_pct(item['median'])} |"
            )
    lines.append("")
    lines.append(
        "The same count on **unadjusted** closes (price return, no dividend) is in the next table. "
        "A dividend-heavy stretch can be “higher” on the adjusted close and flat-to-down on the traded price."
    )
    lines.append("")
    lines.append("| Signal | Horizon | Followed by a higher close (price only) | Mean forward price return |")
    lines.append("| --- | ---: | ---: | ---: |")
    for label, stats in (("Strategy short entry", ctx["sell_fwd_px"]), ("Risk OFF transition", ctx["risk_fwd_px"])):
        for horizon in HORIZONS:
            item = stats[horizon]
            lines.append(
                f"| {label} | {horizon}w | {fmt_pct(item['higher'], signed=False)} | {fmt_pct(item['mean'])} |"
            )
    lines.append("")
    lines.append(
        f"Strategy short entries: **{len(sells)}**. Risk OFF transitions: **{len(risk)}**. "
        f"Weeks that closed below −0.50: **{n_off_weeks}**."
    )
    lines.append("")
    lines.append("## 2000–02, 2008, 2020, 2022")
    lines.append("")
    lines.append(
        "Window returns run from the last weekly close before the window to the last weekly close inside it. "
        "None of the strategy columns include dividends. Each one includes whatever position was already open."
    )
    lines.append("")
    lines.append(
        "The 100% columns use the same signals as the default book with two input changes, so the 25% weight is not hiding the path. "
        "They are not the script defaults."
    )
    lines.append("")
    lines.append("| Window | Default 25% ATR | 100% ATR | 100% exit Off | Buy & hold price | Buy & hold total | Short entries | Risk OFF transitions | Weeks below −0.50 |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for item in ctx["crises"]:
        lines.append(
            f"| {item['name']} | {fmt_pct(item['strategy'])} | {fmt_pct(item['full'])} | "
            f"{fmt_pct(item['exit_off'])} | {fmt_pct(item['bh_price'])} | "
            f"{fmt_pct(item['bh_total'])} | {item['sells']} | {item['risk']} | "
            f"{item['off_weeks']} / {item['weeks']} |"
        )
    lines.append("")
    for item in ctx["crises"]:
        sell_dates = ", ".join(item["sell_dates"]) if item["sell_dates"] else "none"
        risk_dates = ", ".join(item["risk_dates"]) if item["risk_dates"] else "none"
        lines.append(
            f"**{item['name']}.** At the weekly close just before the window ({item['start_date']}) "
            f"the default book was {item['start_pos']} and the rating was {fmt_num(item['start_rating'])}. "
            f"Short entries: {sell_dates}. Risk OFF transitions: {risk_dates}."
        )
        lines.append("")
    lines.append("## Every strategy SELL")
    lines.append("")
    lines.append(
        "Each row is a `shortSignal` fill: flat, cooldown elapsed, rating strictly below −0.50, fill at that week's close. "
        "Forward columns are SPY total returns from that close, not the trade. "
        "Trade return is the short's own price move from entry to exit (positive when the cover was lower), before commission and before the 25% weight. "
        "A blank forward cell means the horizon is past the last week."
    )
    lines.append("")
    lines.append("| Week ending | Rating | MA | Osc | 4w | 13w | 26w | Trade price return | Exit | Bars |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |")
    for row in sells:
        lines.append(
            f"| {row['date']} | {fmt_num(row['rating'])} | {fmt_num(row['rating_ma'])} | {fmt_num(row['rating_osc'])} | "
            f"{fmt_pct(row['fwd4'])} | {fmt_pct(row['fwd13'])} | {fmt_pct(row['fwd26'])} | "
            f"{fmt_pct(row['trade_return'])} | {row['exit_reason']} | {row['bars']} |"
        )
    lines.append("")
    lines.append("The same rows are in [`sell_signals.csv`](sell_signals.csv).")
    lines.append("")
    lines.append("## Every Risk OFF transition")
    lines.append("")
    lines.append(
        "Each row is the first week of a stretch with the total rating below −0.50, which is the Risk OFF alert. "
        "“Short that week” means the strategy also opened a short at that close."
    )
    lines.append("")
    lines.append("| Week ending | Rating | MA | Osc | 4w | 13w | 26w | Strategy short that week |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
    sell_dates = {row["date"] for row in sells}
    for row in risk:
        lines.append(
            f"| {row['date']} | {fmt_num(row['rating'])} | {fmt_num(row['rating_ma'])} | {fmt_num(row['rating_osc'])} | "
            f"{fmt_pct(row['fwd4'])} | {fmt_pct(row['fwd13'])} | {fmt_pct(row['fwd26'])} | "
            f"{'yes' if row['date'] in sell_dates else 'no'} |"
        )
    lines.append("")
    lines.append("The same rows are in [`risk_off_signals.csv`](risk_off_signals.csv).")
    lines.append("")
    lines.append("## Readings below −0.50 that did not survive the weekly close")
    lines.append("")
    lines.append(
        "For each week with at least two sessions and a finite Friday rating, the rating was recomputed after every session except the last, "
        "using a synthetic weekly bar (that week's open, the high and low so far, and that session's close) appended to the prior completed weeks. "
        "That is a daily snapshot of the bar TradingView would still be forming. It is not an intraday tick. "
        "A dip that reversed before the cash close is invisible here."
    )
    lines.append("")
    unconf = mid["unconfirmed"]
    lines.append(
        f"Comparable weeks: **{mid['comparable_weeks']}**. "
        f"Weeks where a pre-final session printed a rating below −0.50: **{mid['dipped']}**. "
        f"Of those, **{mid['dipped_and_confirmed']}** still closed below −0.50 and **{len(unconf)}** did not "
        f"({fmt_pct(mid['unconfirmed_rate_of_dips'], signed=False)} of the midweek dips failed to confirm). "
        f"Median of the deepest pre-close rating on the weeks that failed to confirm: **{fmt_num(mid['median_unconfirmed_min'])}**."
    )
    lines.append("")
    lines.append(
        f"Weeks that *did* close below −0.50: **{mid['confirmed_weeks']}**. "
        f"**{mid['confirmed_visible_earlier']}** of them were already below −0.50 on an earlier session that week, "
        f"and **{mid['confirmed_only_final']}** only crossed on the final session."
    )
    lines.append("")
    if not unconf:
        lines.append("No unconfirmed midweek dips in this sample.")
    elif len(unconf) > 80:
        lines.append(
            f"The {len(unconf)} unconfirmed weeks are listed in [`unconfirmed_midweek.csv`](unconfirmed_midweek.csv)."
        )
    else:
        lines.append("| Week ending | Deepest pre-close rating | Rating at the weekly close |")
        lines.append("| --- | ---: | ---: |")
        for row in unconf:
            lines.append(
                f"| {row['date']} | {fmt_num(row['min_midweek'])} | {fmt_num(row['close_rating'])} |"
            )
        lines.append("")
        lines.append("Also in [`unconfirmed_midweek.csv`](unconfirmed_midweek.csv).")
    lines.append("")
    lines.append("## Limits")
    lines.append("")
    lines.append(
        "The rating is a reimplementation of a public formula, not a download of TradingView's Technical Rating series, "
        "so a week that sits near −0.50 can be classified differently here than on a TradingView chart. "
        "Weekly OHLC cannot show the path inside the week when both a stop and a target are touched. "
        "The one-week delay before a stop can see the high and low follows `process_orders_on_close` without `calc_on_order_fills`; "
        "a different reading of the broker emulator would arm the stop one week earlier and would change some trades. "
        "Dividends are in the forward-return and total-return buy-and-hold figures and are absent from strategy equity. "
        "Shorts pay no borrow fee. Cash earns no interest. The 25% default weight means most of the default equity curve is uninvested capital. "
        "None of the figures is a prediction of the next signal."
    )
    lines.append("")
    lines.append("## Reproduce")
    lines.append("")
    lines.append("```bash")
    lines.append("pip install -r backtests/requirements.txt")
    lines.append("python backtests/trsv549_backtest.py")
    lines.append("```")
    lines.append("")
    lines.append(
        "The script reads [`data/spy_daily.csv`](data/spy_daily.csv) when that file is present and rewrites this README, "
        "the chart, and the signal CSVs. `python backtests/trsv549_backtest.py --refresh` downloads SPY again "
        "(Yahoo Finance via `yfinance`, unadjusted OHLC plus adjusted close; Stooq daily is the fallback and has no adjusted close). "
        "Unit checks for the smoothers, the cooldown/flip timing, and the stop arming delay:"
    )
    lines.append("")
    lines.append("```bash")
    lines.append("python backtests/test_trsv549_backtest.py")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    pd.DataFrame(rows).to_csv(path, index=False)


def self_check(weekly: pd.DataFrame, default: dict) -> None:
    rating = weekly["rating_total"].to_numpy(dtype=float)
    finite = rating[np.isfinite(rating)]
    if len(finite) == 0:
        raise RuntimeError("no finite ratings")
    if finite.min() < -1.0000001 or finite.max() > 1.0000001:
        raise RuntimeError(f"rating out of range {finite.min()} {finite.max()}")
    for entry in default["entries"]:
        if entry["side"] == "short" and not entry["rating"] < -STRONG_BOUND:
            raise RuntimeError("short entry was not below the bound")
        if entry["side"] == "long" and not entry["rating"] > STRONG_BOUND:
            raise RuntimeError("long entry was not above the bound")
    # Causality: the rating at i depends only on bars up to i.
    high = weekly["high"].to_numpy(dtype=float)
    low = weekly["low"].to_numpy(dtype=float)
    close = weekly["close"].to_numpy(dtype=float)
    volume = weekly["volume"].to_numpy(dtype=float)
    for i in (len(weekly) // 3, len(weekly) // 2, len(weekly) - 1):
        again = compute_ratings(high[: i + 1], low[: i + 1], close[: i + 1], volume[: i + 1])
        a = again["rating_total"][-1]
        b = rating[i]
        if np.isfinite(a) or np.isfinite(b):
            if not np.isfinite(a) or not np.isfinite(b) or abs(a - b) > 1e-8:
                raise RuntimeError(f"rating lookahead mismatch at {i}: {a} vs {b}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Backtest TRSv549 on SPY weekly bars.")
    parser.add_argument("--refresh", action="store_true", help="Redownload SPY instead of using the cache.")
    parser.add_argument("--cache", type=Path, default=ROOT / "data" / "spy_daily.csv")
    parser.add_argument("--outdir", type=Path, default=ROOT)
    parser.add_argument("--skip-midweek", action="store_true", help="Skip the daily forming-bar study.")
    args = parser.parse_args(argv)

    print("Loading SPY daily bars...", flush=True)
    daily = load_daily(args.cache, args.refresh)
    weekly, groups = build_weekly(daily)
    print(f"Computing weekly ratings on {len(weekly)} bars...", flush=True)
    fields = compute_ratings(
        weekly["high"].to_numpy(dtype=float),
        weekly["low"].to_numpy(dtype=float),
        weekly["close"].to_numpy(dtype=float),
        weekly["volume"].to_numpy(dtype=float),
    )
    for key, values in fields.items():
        weekly[key] = values

    valid = np.where(np.isfinite(weekly["rating_total"].to_numpy(dtype=float)))[0]
    if len(valid) == 0:
        raise RuntimeError("rating never became finite")
    window = weekly.iloc[int(valid[0]) :].reset_index(drop=True)
    # Groups must be sliced with the same offset so midweek history stays aligned to `weekly`,
    # while the strategy itself starts at the first finite rating (earlier bars cannot trade).
    print("Simulating strategy variants...", flush=True)
    default = run_variant(window)
    full = run_variant(window, qty_pct=100.0)
    exit_off = run_variant(window, qty_pct=100.0, exit_mode="Off", use_trail=False)
    print("Self-check...", flush=True)
    self_check(weekly, default)

    dates = [pd.Timestamp(d).date() for d in window["week_end"]]
    n_weeks = len(window)
    close = window["close"].to_numpy(dtype=float)
    adj = window["adj_close"].to_numpy(dtype=float)
    rating = window["rating_total"].to_numpy(dtype=float)
    rating_ma = window["rating_ma"].to_numpy(dtype=float)
    rating_osc = window["rating_osc"].to_numpy(dtype=float)

    bh_price = buy_hold_equity(close)
    bh_total = buy_hold_equity(adj)
    # Week-end drawdown for the buy-and-hold curves. They have no separate intraweek book.
    bh_price_dd = max_drawdown(bh_price)
    bh_total_dd = max_drawdown(bh_total)

    def bh_row(name: str, equity: np.ndarray, dd: float) -> dict:
        return {
            "name": name,
            "cagr": cagr(INITIAL_CAPITAL, float(equity[-1]), dates[0], dates[-1]),
            "max_dd": dd,
            "max_dd_path": np.nan,
            "max_dd_date": None,
            "end": float(equity[-1]),
            "time": 1.0,
            "trades": 1,
        }

    rows = [
        variant_row("TRSv549 default (25% equity, ATR exits, 0.05% commission)", default, dates, n_weeks),
        variant_row("Sensitivity: same rules, 100% of equity", full, dates, n_weeks),
        variant_row("Sensitivity: exit mode Off, 100% of equity", exit_off, dates, n_weeks),
        bh_row("Buy & hold SPY, price only (no commission)", bh_price, bh_price_dd),
        bh_row("Buy & hold SPY, total return (adjusted close)", bh_total, bh_total_dd),
    ]

    trade_by_entry = {t["entry_i"]: t for t in default["trades"]}
    sells = []
    for entry in default["entries"]:
        if entry["side"] != "short":
            continue
        trade = trade_by_entry.get(entry["i"])
        i = entry["i"]
        sells.append(
            {
                "date": fmt_date(entry["date"]),
                "rating": entry["rating"],
                "rating_ma": float(rating_ma[i]),
                "rating_osc": float(rating_osc[i]),
                "close": float(close[i]),
                "adj_close": float(adj[i]),
                "fwd4": fwd_at(adj, i, 4),
                "fwd13": fwd_at(adj, i, 13),
                "fwd26": fwd_at(adj, i, 26),
                "fwd4_price": fwd_at(close, i, 4),
                "fwd13_price": fwd_at(close, i, 13),
                "fwd26_price": fwd_at(close, i, 26),
                "trade_return": float(trade["price_return"]) if trade else float("nan"),
                "exit_reason": trade["exit_reason"] if trade else "open",
                "bars": trade["bars_held"] if trade else "open",
                "exit_date": fmt_date(trade["exit_date"]) if trade else "",
            }
        )
    sell_idx = [e["i"] for e in default["entries"] if e["side"] == "short"]
    transitions = np.where(risk_off_transitions(rating))[0]
    risk_rows = []
    for i in transitions:
        risk_rows.append(
            {
                "date": fmt_date(dates[i]),
                "rating": float(rating[i]),
                "rating_ma": float(rating_ma[i]),
                "rating_osc": float(rating_osc[i]),
                "close": float(close[i]),
                "adj_close": float(adj[i]),
                "fwd4": fwd_at(adj, i, 4),
                "fwd13": fwd_at(adj, i, 13),
                "fwd26": fwd_at(adj, i, 26),
                "fwd4_price": fwd_at(close, i, 4),
                "fwd13_price": fwd_at(close, i, 13),
                "fwd26_price": fwd_at(close, i, 26),
            }
        )

    crises = []
    for name, start, end in CRISIS_WINDOWS:
        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        inside = [i for i, d in enumerate(dates) if start_ts <= pd.Timestamp(d) <= end_ts]
        before = [i for i, d in enumerate(dates) if pd.Timestamp(d) < start_ts]
        start_i = before[-1] if before else (inside[0] if inside else 0)
        pos_code = int(default["position"][start_i]) if before else 0
        # Position at the prior week's close is what the window opens with.
        start_pos = {1: "long", -1: "short", 0: "flat"}.get(pos_code, "flat")
        sell_in = [s for s in sells if start <= s["date"] <= end]
        risk_in = [s for s in risk_rows if start <= s["date"] <= end]
        off_weeks = int(np.sum((rating[inside] < -STRONG_BOUND) & np.isfinite(rating[inside]))) if inside else 0
        crises.append(
            {
                "name": name,
        "strategy": window_return(dates, default["equity"], start, end),
        "full": window_return(dates, full["equity"], start, end),
        "exit_off": window_return(dates, exit_off["equity"], start, end),
        "bh_price": window_return(dates, close, start, end),
                "bh_total": window_return(dates, adj, start, end),
                "sells": len(sell_in),
                "sell_dates": [s["date"] for s in sell_in],
                "risk": len(risk_in),
                "risk_dates": [s["date"] for s in risk_in],
                "off_weeks": off_weeks,
                "weeks": len(inside),
                "start_pos": start_pos,
                "start_rating": float(rating[start_i]),
                "start_date": fmt_date(dates[start_i]),
            }
        )

    if args.skip_midweek:
        mid = {
            "comparable_weeks": 0,
            "dipped": 0,
            "dipped_and_confirmed": 0,
            "unconfirmed": [],
            "unconfirmed_rate_of_dips": float("nan"),
            "confirmed_weeks": 0,
            "confirmed_visible_earlier": 0,
            "confirmed_only_final": 0,
            "median_unconfirmed_min": float("nan"),
        }
    else:
        print("Scanning midweek snapshots (this recomputes the rating on each forming week)...", flush=True)
        mid = midweek_study(weekly, groups, weekly["rating_total"].to_numpy(dtype=float))
        print(
            f"Midweek dips that did not confirm: {len(mid['unconfirmed'])} of {mid['dipped']}",
            flush=True,
        )

    adjusted = bool(daily.attrs.get("adjusted", True))
    # Cached CSV does not keep attrs if we only inferred them. Recompute.
    if "adj_close" in daily.columns:
        adjusted = not np.allclose(
            daily["adj_close"].to_numpy(dtype=float),
            daily["close"].to_numpy(dtype=float),
            equal_nan=True,
        )
    source = str(daily.attrs.get("source", args.cache))

    ctx = {
        "dates": dates,
        "n_weeks": n_weeks,
        "n_all_weeks": len(weekly),
        "all_start": fmt_date(weekly["week_end"].iloc[0]),
        "all_end": fmt_date(weekly["week_end"].iloc[-1]),
        "dropped_partial": bool(weekly.attrs.get("dropped_partial_week", False)),
        "rating": rating,
        "rating_ma": rating_ma,
        "rating_min": float(np.nanmin(rating)),
        "rating_max": float(np.nanmax(rating)),
        "weeks_above": int(np.sum(np.isfinite(rating) & (rating > STRONG_BOUND))),
        "adjusted": adjusted,
        "source": source,
        "daily_rows": len(daily),
        "daily_start": fmt_date(daily["date"].iloc[0]),
        "daily_end": fmt_date(daily["date"].iloc[-1]),
        "default": default,
        "full": full,
        "exit_off": exit_off,
        "rows": rows,
        "sells": sells,
        "risk_rows": risk_rows,
        "sell_fwd_adj": forward_stats(adj, sell_idx),
        "sell_fwd_px": forward_stats(close, sell_idx),
        "risk_fwd_adj": forward_stats(adj, list(transitions)),
        "risk_fwd_px": forward_stats(close, list(transitions)),
        "mid": mid,
        "crises": crises,
    }

    outdir = args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    report = render_report(ctx)
    (outdir / "README.md").write_text(report, encoding="utf-8")
    write_csv(outdir / "sell_signals.csv", sells)
    write_csv(outdir / "risk_off_signals.csv", risk_rows)
    write_csv(outdir / "unconfirmed_midweek.csv", mid["unconfirmed"])
    equity_frame = pd.DataFrame(
        {
            "week_end": dates,
            "strategy_default": default["equity"],
            "strategy_100pct_atr": full["equity"],
            "strategy_100pct_exit_off": exit_off["equity"],
            "buy_hold_price": bh_price,
            "buy_hold_total": bh_total,
            "rating_total": rating,
            "position_default": default["position"],
        }
    )
    equity_frame.to_csv(outdir / "equity_curve.csv", index=False)
    save_chart(
        outdir / "equity_curves.png",
        dates,
        {
            "Buy & hold, total return": bh_total,
            "Buy & hold, price only": bh_price,
            "TRSv549 default (25% equity, ATR exits)": default["equity"],
            "Sensitivity: 100% equity, ATR exits": full["equity"],
            "Sensitivity: 100% equity, exit mode Off": exit_off["equity"],
        },
    )
    print(f"Wrote {outdir / 'README.md'}")
    for row in rows:
        print(f"{row['name']}: CAGR {fmt_pct(row['cagr'])}  DD {fmt_pct(row['max_dd'])}  trades {row['trades']}")


if __name__ == "__main__":
    main()
