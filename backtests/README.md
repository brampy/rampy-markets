# TRSv549 on SPY weekly — historical backtest

This is a historical simulation of [`tradingview/source/TRSv549.pine`](../tradingview/source/TRSv549.pine) and the Risk OFF state in [`tradingview/source/Risk_OnOff.pine`](../tradingview/source/Risk_OnOff.pine), on SPY weekly bars. It records what those rules did on past prices. It is not a forecast, a recommendation, or investment advice.

## Where the Pine code differs from the short description

The request described a weekly SELL below −0.50 when flat, with a 3-bar cooldown, confirmed at the bar close, and Risk OFF on that same condition. Several of those details do not match the scripts. The code was followed.

1. **A SELL is a short entry, not an exit to cash.** `shortSignal` calls `strategy.entry("Short", ...)`. The same script opens a long when the rating is above +0.50. Both sides are enabled (`Use_Only_Buy` and `Use_Only_Sell` default to false).
2. **The default exit is an ATR bracket, not “hold until the rating recovers.”** `exitMode` defaults to `"ATR"`: stop 2×ATR(14), target 3×ATR(14), trailing stop on, activation 2.5×ATR, trail offset 1.5×ATR. A trade can close while the rating is still past the bound. The cooldown counts from the last entry, so a stop-out can be re-entered after 3 bars.
3. **A flip close does not reverse in the same week.** `Use_Flip` closes a long when the rating is below −0.50 and closes a short when it is above +0.50. Entries require a flat position. `calc_on_order_fills` is left false, so the script still sees the old position on the flip bar and the opposite entry waits for a later bar.
4. **Risk OFF is not a strategy SELL.** In `Risk_OnOff.pine`, Risk OFF is only `score < -0.50`. There is no flat check and no cooldown. The alert fires on the first week of a Risk OFF stretch (`riskOff and not riskOff[1]`). A strategy short fires only when the account is flat, the cooldown has elapsed, and the rating is still below −0.50.
5. **The HMA trend filter is off.** `Use_TrendFilter` defaults to false. The length-14 HMA is plotted and ignored.
6. **Size, costs, and the bound.** Orders are 25% of equity. Commission is 0.05% of notional per fill. Initial capital is $10,000. Pyramiding is 0. The bound is strict: the rating must be below −0.50, not equal to it. `process_orders_on_close` is true and `calc_on_every_tick` is false, so entries and flip closes fill at the weekly close.

On this sample the rating finished a week below −0.50 on **59** weeks. Of those, **19** opened a strategy short, **40** were already short, **0** closed an existing long (the short, if it came, waited), **0** were flat but blocked by the 3-bar cooldown, and **0** fell in none of those buckets. A long was never still open on a week that closed below −0.50: the ATR bracket had already flattened it. That is why the flip-a-long count is zero. Only one trade in the default run exited by flip, and it was a short closed by a rating above +0.50.

The rating is above +0.50 on **303** weeks and below −0.50 on **59**. The default book is nevertheless long for **952** weeks. A long is not closed when the rating falls back through +0.50. It stays open until the ATR bracket fills or the rating crosses below −0.50. The lowest weekly close of the total rating in the test window is **-0.65** and the highest is **0.68**. A full MA sell (−1) averaged with a neutral oscillator group is exactly −0.50, and the bound is strict, so that week is not a SELL. Several oscillators only vote at an extreme (RSI sells only above 70 and falling; below 30 and rising is a buy). The total therefore spends a lot of downtrends just above the line.

## Rating formula, and what was approximated

TRSv549 calls `TradingView/TechnicalRating/3` `calcRatingAll()` with the input `Rating is based on = All`. That total is the average of two group averages. Each component votes +1, 0, or −1. The MA group is 15 votes: SMA and EMA at 10, 20, 30, 50, 100, and 200, Hull MA 9, VWMA 20, and Ichimoku (9, 26, 52). The oscillator group is 11 votes: RSI 14, Stochastic 14/3/3, CCI 20, ADX/DMI 14, Awesome Oscillator, Momentum 10, MACD 12/26/9, Stochastic RSI 14/14/3/3, Williams %R 14, Bull Bear Power, and Ultimate Oscillator 7/14/28. The published conditions are the TradingView help-center rules (RSI buy only below 30 and rising, and the matching rules for the other oscillators). Moving-average votes are +1 when close is above the average.

Places this Python port can differ from a TradingView server run:

- **ADX sell side.** The v3 library requires a *rising* ADX for both the buy and the sell vote (`adx > 20 and adx > adx[1]`). The screener help page says the same. The newer Technical Ratings *indicator* help page says the sell side needs a *falling* ADX. This backtest follows the library the strategy imports.
- **Ichimoku uses the displaced cloud.** The library compares `lead1[26]` and `lead2[26]` (the spans shifted 26 bars), not the unshifted values. The help page does not mention the shift. The library was followed.
- **CCI is on close.** The library calls `ta.cci(close, 20)`. The bare `ta.cci` default source is hlc3. Close was used.
- **Bull/Bear Power uses EMA(13).** Power is `high - ema(close, 13)` and `low - ema(close, 13)`. The trend test inside that one component is close versus EMA(50). A library overview page mentions period 50 for Bull Bear Power; the v3 source uses 13 for the power and 50 for the trend test.
- **Hull MA(9).** Half-length is truncated to 4 and the final WMA length is 3, which is the form that public replications of `ta.hma(close, 9)` use. If TradingView's built-in rounds the half-length to 5 instead, only 1 of 15 MA votes changes, so the total rating can move by at most 1/30.
- **Missing components blank the group.** Pine `array.avg` was treated as `na` if any vote is `na`. SMA(200) is the last MA to start. Until the MA group exists, the library sets the total rating equal to the oscillator group alone (it does not divide by 2). This port does that too. The MA group first becomes available on **1996-11-22**. **0** strategy shorts and **0** Risk OFF transitions fall before that date and are oscillator-only ratings.
- **Smoothing.** EMAs seed with the first close, as Pine does, not with an SMA. RSI, ATR, and ADX use Wilder's RMA seeded by an SMA. The EMA seed is negligible for later decades and matters in the early years.
- **No tick-level match.** Nothing here was exported from TradingView's servers. Session boundaries, a revised print, or a one-tick difference in a vote can move a rating that sits near −0.50 across the bound.

## Data and accounting

Daily bars: **8511** SPY sessions from **1993-01-29** to **2026-11-19**, source `data/spy_daily.csv (Yahoo Finance SPY, unadjusted OHLC plus adjusted close)`. Weekly bars are Monday–Friday groups of those sessions (pandas `W-FRI`), dated on the last session of the week, which is when a weekly close confirms. That produces **1764** weekly bars from **1993-01-29** through **2026-11-13**, and **1730** weeks in the test window once a rating exists (**1993-09-24** to **2026-11-13**). The newest week in the download did not end on a Friday, so it was left out; that bar had not confirmed.

Ratings, ATR, and fills use **unadjusted OHLC**. SPY has not split; Yahoo's unadjusted prices match a default TradingView chart, which is not dividend-adjusted. Forward returns (“what SPY did N weeks later”) and the total-return buy-and-hold use **adjusted closes**, so dividends are included. The strategy equity itself is marked on unadjusted fills and does **not** add dividends, borrow fees, or cash interest. That is the TradingView strategy-tester convention on an unadjusted chart. Buy and hold is shown both ways: price only (the same prices the strategy trades) and, when adjusted closes exist, total return (what a holder of SPY was paid).

Fill assumptions, stated because they are not unique: if one weekly bar trades through both the stop and the target, the extreme closer to the open is assumed to have happened first. An open exactly midway takes the low first. The bracket is first armed on the week *after* entry; on that week only the close can fill it. The following weeks test the prior close's bracket against the high and low. There is no slippage. Shares can be fractional. A short is modeled as cash proceeds and a later buy-to-cover, with no financing cost. Commission is 0.05% of notional on the entry fill and again on the exit fill.

Time in market is the share of test-window weeks that began with a position already open, so that week's range was actually traded. An entry at Friday's close starts counting the following week. CAGR compounds terminal equity from the $10,000 start over the calendar span of the test window (days / 365.25). Max drawdown is the largest peak-to-trough decline of week-end equity. A second figure also marks open/high/low while a position is on, which is closer to an intrabar drawdown and is still only a weekly OHLC path.

## Results

The default row is the script as written. The next two rows change an input on purpose: position size 100% instead of 25%, and exit mode Off (no ATR bracket; positions close only on the opposite strong bound) at 100% of equity. They are there so the 25% cash weight and the ATR stops are visible separately from the rating. They are not the script defaults.

| Run | CAGR | Max DD (week-end) | Max DD (with intraweek marks) | Ending equity | Time in market | Closed trades |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TRSv549 default (25% equity, ATR exits, 0.05% commission) | +0.6% | -14.9% | -15.4% | $12,175 | 65.5% | 90 |
| Sensitivity: same rules, 100% of equity | +1.8% | -48.2% | -49.1% | $17,979 | 65.5% | 90 |
| Sensitivity: exit mode Off, 100% of equity | +5.2% | -51.7% | -52.8% | $54,466 | 85.0% | 12 |
| Buy & hold SPY, price only (no commission) | +8.8% | -55.9% | — | $164,777 | 100.0% | 1 |
| Buy & hold SPY, total return (adjusted close) | +10.8% | -54.6% | — | $295,626 | 100.0% | 1 |

Default-run week-end drawdown bottomed on **2011-11-25**. Path drawdown bottomed on **2011-11-25**. Closed trades by exit reason: flip 1, stop 37, target 35, trail 17. Of 90 closed trades, 52 had positive net P&L after commission. Weeks carried long: 952. Weeks carried short: 181. Position still open at the last week: **long**, entered 2026-07-02 at 744.78.

A 25% position in a market that rose for most of the sample spends most of its capital in cash, so its CAGR is not a like-for-like read of the signal against a fully invested buy and hold. The 100% rows are the comparison that isolates the signal and the exit rule. Price-only buy and hold is the comparison that uses the same unadjusted prices as the fills. Total-return buy and hold is higher by about the dividends the strategy equity never receives.

![Equity curves](equity_curves.png)

### What followed a SELL, and what followed Risk OFF

A “higher price” is an adjusted close above the signal week's adjusted close, 4, 13, or 26 **weekly bars** later (not 28 calendar days). That is the false-alarm rate asked for: the signal fired, and SPY was higher at that horizon. It ignores the ATR stop. The trade column further down is the strategy's own short, which may have been stopped out first. Horizons that run off the end of the sample are left out of the rate.

| Signal | Horizon | Signals with a later bar | Followed by a higher adjusted close | Mean forward total return | Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Strategy short entry | 4w | 19 | 57.9% | +2.1% | +6.1% |
| Strategy short entry | 13w | 19 | 57.9% | +2.5% | +2.9% |
| Strategy short entry | 26w | 19 | 47.4% | +2.2% | -1.6% |
| Risk OFF transition | 4w | 34 | 52.9% | +1.7% | +1.9% |
| Risk OFF transition | 13w | 34 | 58.8% | +2.6% | +3.6% |
| Risk OFF transition | 26w | 34 | 61.8% | +5.2% | +6.2% |

The same count on **unadjusted** closes (price return, no dividend) is in the next table. A dividend-heavy stretch can be “higher” on the adjusted close and flat-to-down on the traded price.

| Signal | Horizon | Followed by a higher close (price only) | Mean forward price return |
| --- | ---: | ---: | ---: |
| Strategy short entry | 4w | 57.9% | +1.9% |
| Strategy short entry | 13w | 57.9% | +2.1% |
| Strategy short entry | 26w | 47.4% | +1.2% |
| Risk OFF transition | 4w | 52.9% | +1.5% |
| Risk OFF transition | 13w | 55.9% | +2.1% |
| Risk OFF transition | 26w | 58.8% | +4.3% |

Strategy short entries: **19**. Risk OFF transitions: **34**. Weeks that closed below −0.50: **59**.

## 2000–02, 2008, 2020, 2022

Window returns run from the last weekly close before the window to the last weekly close inside it. None of the strategy columns include dividends. Each one includes whatever position was already open.

The 100% columns use the same signals as the default book with two input changes, so the 25% weight is not hiding the path. They are not the script defaults.

| Window | Default 25% ATR | 100% ATR | 100% exit Off | Buy & hold price | Buy & hold total | Short entries | Risk OFF transitions | Weeks below −0.50 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000-2002 | -0.7% | -7.7% | +17.0% | -40.5% | -38.1% | 9 | 15 | 26 / 156 |
| 2008 | +1.8% | +5.7% | +15.8% | -40.8% | -39.4% | 4 | 5 | 13 / 52 |
| 2020 | -0.9% | -5.4% | -13.0% | +15.8% | +18.0% | 1 | 1 | 1 / 53 |
| 2022 | -8.1% | -29.4% | -30.1% | -19.5% | -18.2% | 1 | 2 | 2 / 52 |

**2000-2002.** At the weekly close just before the window (1999-12-31) the default book was long and the rating was 0.45. Short entries: 2000-12-01, 2001-03-23, 2001-08-10, 2001-09-21, 2002-02-08, 2002-06-21, 2002-07-19, 2002-08-30, 2002-12-27. Risk OFF transitions: 2000-12-01, 2001-02-23, 2001-03-16, 2001-08-10, 2001-08-31, 2001-09-21, 2002-02-08, 2002-04-12, 2002-04-26, 2002-05-10, 2002-05-24, 2002-07-12, 2002-08-30, 2002-09-27, 2002-12-27.

**2008.** At the weekly close just before the window (2007-12-28) the default book was long and the rating was -0.09. Short entries: 2008-03-07, 2008-06-27, 2008-09-19, 2008-10-10. Risk OFF transitions: 2008-03-07, 2008-06-27, 2008-09-05, 2008-11-14, 2008-12-26.

**2020.** At the weekly close just before the window (2019-12-27) the default book was long and the rating was 0.55. Short entries: 2020-03-20. Risk OFF transitions: 2020-03-20.

**2022.** At the weekly close just before the window (2021-12-31) the default book was long and the rating was 0.41. Short entries: 2022-09-30. Risk OFF transitions: 2022-09-30, 2022-10-14.

## Every strategy SELL

Each row is a `shortSignal` fill: flat, cooldown elapsed, rating strictly below −0.50, fill at that week's close. Forward columns are SPY total returns from that close, not the trade. Trade return is the short's own price move from entry to exit (positive when the cover was lower), before commission and before the 25% weight. A blank forward cell means the horizon is past the last week.

| Week ending | Rating | MA | Osc | 4w | 13w | 26w | Trade price return | Exit | Bars |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 2000-12-01 | -0.52 | -0.67 | -0.36 | -0.5% | -6.2% | -3.6% | +14.2% | target | 16 |
| 2001-03-23 | -0.51 | -0.93 | -0.09 | +8.8% | +7.6% | -14.5% | -11.4% | stop | 7 |
| 2001-08-10 | -0.51 | -0.93 | -0.09 | -8.9% | -5.2% | -7.0% | +15.3% | target | 6 |
| 2001-09-21 | -0.64 | -1.00 | -0.27 | +10.4% | +18.6% | +19.0% | -12.9% | stop | 3 |
| 2002-02-08 | -0.51 | -0.93 | -0.09 | +6.3% | -3.7% | -16.5% | +4.9% | trail | 19 |
| 2002-06-21 | -0.64 | -1.00 | -0.27 | -14.7% | -14.7% | -8.5% | +14.9% | target | 4 |
| 2002-07-19 | -0.64 | -1.00 | -0.27 | +10.0% | +5.1% | +8.0% | -13.5% | stop | 5 |
| 2002-08-30 | -0.60 | -0.93 | -0.27 | -9.4% | +2.9% | -6.6% | +7.0% | trail | 7 |
| 2002-12-27 | -0.56 | -0.93 | -0.18 | -1.1% | -0.4% | +12.6% | -9.2% | stop | 20 |
| 2008-03-07 | -0.65 | -0.93 | -0.36 | +6.1% | +5.6% | -3.1% | -9.2% | stop | 8 |
| 2008-06-27 | -0.56 | -0.93 | -0.18 | -1.6% | -4.7% | -30.7% | +4.4% | trail | 12 |
| 2008-09-19 | -0.51 | -0.93 | -0.09 | -24.9% | -28.4% | -37.2% | +15.6% | target | 3 |
| 2008-10-10 | -0.59 | -1.00 | -0.18 | +6.1% | +1.5% | -1.6% | +10.5% | trail | 23 |
| 2010-05-21 | -0.52 | -0.67 | -0.36 | +2.9% | -1.0% | +11.4% | -6.8% | flip | 20 |
| 2011-08-19 | -0.60 | -0.93 | -0.27 | +8.4% | +8.9% | +22.5% | -9.6% | stop | 2 |
| 2011-09-23 | -0.60 | -0.93 | -0.27 | +9.2% | +12.0% | +24.3% | -11.1% | stop | 5 |
| 2016-01-08 | -0.52 | -0.67 | -0.36 | -2.1% | +7.1% | +12.0% | -6.9% | stop | 12 |
| 2020-03-20 | -0.65 | -0.93 | -0.36 | +25.3% | +35.5% | +45.7% | -15.5% | stop | 3 |
| 2022-09-30 | -0.64 | -1.00 | -0.27 | +8.9% | +7.6% | +15.6% | -10.9% | stop | 6 |

The same rows are in [`sell_signals.csv`](sell_signals.csv).

## Every Risk OFF transition

Each row is the first week of a stretch with the total rating below −0.50, which is the Risk OFF alert. “Short that week” means the strategy also opened a short at that close.

| Week ending | Rating | MA | Osc | 4w | 13w | 26w | Strategy short that week |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2000-12-01 | -0.52 | -0.67 | -0.36 | -0.5% | -6.2% | -3.6% | yes |
| 2001-02-23 | -0.52 | -0.67 | -0.36 | -8.1% | +2.8% | -4.2% | no |
| 2001-03-16 | -0.65 | -0.93 | -0.36 | +3.3% | +6.2% | -4.0% | no |
| 2001-08-10 | -0.51 | -0.93 | -0.09 | -8.9% | -5.2% | -7.0% | yes |
| 2001-08-31 | -0.64 | -1.00 | -0.27 | -8.2% | +0.3% | +0.4% | no |
| 2001-09-21 | -0.64 | -1.00 | -0.27 | +10.4% | +18.6% | +19.0% | yes |
| 2002-02-08 | -0.51 | -0.93 | -0.09 | +6.3% | -3.7% | -16.5% | yes |
| 2002-04-12 | -0.51 | -0.93 | -0.09 | -5.1% | -17.3% | -23.9% | no |
| 2002-04-26 | -0.60 | -0.93 | -0.27 | +1.2% | -20.0% | -15.3% | no |
| 2002-05-10 | -0.60 | -0.93 | -0.27 | -2.3% | -13.3% | -14.5% | no |
| 2002-05-24 | -0.58 | -0.80 | -0.36 | -8.3% | -12.7% | -13.4% | no |
| 2002-07-12 | -0.55 | -1.00 | -0.09 | -0.6% | -8.0% | +2.3% | no |
| 2002-08-30 | -0.60 | -0.93 | -0.27 | -9.4% | +2.9% | -6.6% | yes |
| 2002-09-27 | -0.59 | -1.00 | -0.18 | +9.0% | +6.1% | +5.7% | no |
| 2002-12-27 | -0.56 | -0.93 | -0.18 | -1.1% | -0.4% | +12.6% | yes |
| 2003-01-24 | -0.51 | -0.93 | -0.09 | -1.4% | +4.9% | +16.9% | no |
| 2003-02-28 | -0.54 | -0.80 | -0.27 | +2.5% | +14.7% | +20.4% | no |
| 2003-03-14 | -0.54 | -0.80 | -0.27 | +4.0% | +18.8% | +22.7% | no |
| 2008-03-07 | -0.65 | -0.93 | -0.36 | +6.1% | +5.6% | -3.1% | yes |
| 2008-06-27 | -0.56 | -0.93 | -0.18 | -1.6% | -4.7% | -30.7% | yes |
| 2008-09-05 | -0.64 | -1.00 | -0.27 | -10.8% | -28.9% | -43.8% | no |
| 2008-11-14 | -0.59 | -1.00 | -0.18 | +2.7% | -3.7% | +4.0% | no |
| 2008-12-26 | -0.64 | -1.00 | -0.27 | -4.6% | -5.7% | +6.7% | no |
| 2009-02-27 | -0.55 | -1.00 | -0.09 | +11.2% | +26.1% | +41.6% | no |
| 2010-05-21 | -0.52 | -0.67 | -0.36 | +2.9% | -1.0% | +11.4% | yes |
| 2010-06-04 | -0.52 | -0.67 | -0.36 | -3.9% | +4.3% | +16.2% | no |
| 2010-07-02 | -0.54 | -0.80 | -0.27 | +7.9% | +12.7% | +24.4% | no |
| 2010-08-13 | -0.54 | -0.80 | -0.27 | +2.9% | +11.6% | +24.2% | no |
| 2011-08-19 | -0.60 | -0.93 | -0.27 | +8.4% | +8.9% | +22.5% | yes |
| 2011-09-23 | -0.60 | -0.93 | -0.27 | +9.2% | +12.0% | +24.3% | yes |
| 2016-01-08 | -0.52 | -0.67 | -0.36 | -2.1% | +7.1% | +12.0% | yes |
| 2020-03-20 | -0.65 | -0.93 | -0.36 | +25.3% | +35.5% | +45.7% | yes |
| 2022-09-30 | -0.64 | -1.00 | -0.27 | +8.9% | +7.6% | +15.6% | yes |
| 2022-10-14 | -0.52 | -0.87 | -0.18 | +11.4% | +11.9% | +16.3% | no |

The same rows are in [`risk_off_signals.csv`](risk_off_signals.csv).

## Readings below −0.50 that did not survive the weekly close

For each week with at least two sessions and a finite Friday rating, the rating was recomputed after every session except the last, using a synthetic weekly bar (that week's open, the high and low so far, and that session's close) appended to the prior completed weeks. That is a daily snapshot of the bar TradingView would still be forming. It is not an intraday tick. A dip that reversed before the cash close is invisible here.

Comparable weeks: **1729**. Weeks where a pre-final session printed a rating below −0.50: **87**. Of those, **54** still closed below −0.50 and **33** did not (37.9% of the midweek dips failed to confirm). Median of the deepest pre-close rating on the weeks that failed to confirm: **-0.56**.

Weeks that *did* close below −0.50: **59**. **54** of them were already below −0.50 on an earlier session that week, and **5** only crossed on the final session.

| Week ending | Deepest pre-close rating | Rating at the weekly close |
| --- | ---: | ---: |
| 2001-04-06 | -0.51 | -0.49 |
| 2001-07-13 | -0.60 | -0.22 |
| 2001-07-27 | -0.64 | -0.48 |
| 2001-08-24 | -0.59 | -0.48 |
| 2001-10-12 | -0.57 | -0.45 |
| 2001-11-02 | -0.65 | -0.45 |
| 2002-02-22 | -0.51 | -0.45 |
| 2002-06-28 | -0.59 | -0.43 |
| 2002-07-05 | -0.55 | -0.34 |
| 2002-07-26 | -0.59 | -0.50 |
| 2002-08-09 | -0.52 | -0.48 |
| 2002-10-11 | -0.68 | -0.48 |
| 2002-10-18 | -0.57 | -0.27 |
| 2003-02-14 | -0.51 | -0.40 |
| 2008-03-14 | -0.51 | -0.47 |
| 2008-03-20 | -0.60 | -0.38 |
| 2008-04-04 | -0.52 | -0.13 |
| 2008-07-18 | -0.58 | -0.31 |
| 2008-07-25 | -0.52 | -0.43 |
| 2008-08-08 | -0.57 | -0.31 |
| 2008-08-22 | -0.65 | -0.42 |
| 2008-11-07 | -0.52 | -0.48 |
| 2008-12-05 | -0.59 | -0.48 |
| 2009-01-02 | -0.55 | -0.18 |
| 2009-03-13 | -0.52 | -0.25 |
| 2010-05-28 | -0.54 | -0.34 |
| 2010-07-23 | -0.52 | 0.04 |
| 2011-08-12 | -0.60 | -0.40 |
| 2011-10-07 | -0.56 | -0.42 |
| 2018-12-28 | -0.56 | -0.27 |
| 2020-03-13 | -0.65 | -0.47 |
| 2020-03-27 | -0.51 | -0.35 |
| 2022-05-13 | -0.52 | -0.47 |

Also in [`unconfirmed_midweek.csv`](unconfirmed_midweek.csv).

## Limits

The rating is a reimplementation of a public formula, not a download of TradingView's Technical Rating series, so a week that sits near −0.50 can be classified differently here than on a TradingView chart. Weekly OHLC cannot show the path inside the week when both a stop and a target are touched. The one-week delay before a stop can see the high and low follows `process_orders_on_close` without `calc_on_order_fills`; a different reading of the broker emulator would arm the stop one week earlier and would change some trades. Dividends are in the forward-return and total-return buy-and-hold figures and are absent from strategy equity. Shorts pay no borrow fee. Cash earns no interest. The 25% default weight means most of the default equity curve is uninvested capital. None of the figures is a prediction of the next signal.

## Reproduce

```bash
pip install -r backtests/requirements.txt
python backtests/trsv549_backtest.py
```

The script reads [`data/spy_daily.csv`](data/spy_daily.csv) when that file is present and rewrites this README, the chart, and the signal CSVs. `python backtests/trsv549_backtest.py --refresh` downloads SPY again (Yahoo Finance via `yfinance`, unadjusted OHLC plus adjusted close; Stooq daily is the fallback and has no adjusted close). Unit checks for the smoothers, the cooldown/flip timing, and the stop arming delay:

```bash
python backtests/test_trsv549_backtest.py
```
