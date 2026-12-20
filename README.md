# rampy-markets

TradingView Pine Script and markets tooling by **Bob Rampy** ([@brampy](https://github.com/brampy), X [@TraderRambo](https://x.com/TraderRambo)).

This repository is the public home for Bob's chart work: Pine v6 indicators and strategies, market-regime tools, a residual-σ linear regression channel, a guarded Supertrend, and **Congress Tape**, a Next.js explorer for public congressional disclosures. Scripts favor regular candles and on-chart dashboards that show the live reading without changing orders. Confirmed-bar alerts are in TRSv550, Risk On/Off v2, and Supertrend on `main`.

Use the current revision on the chart. Prior files stay in the tree so a later change can be compared against the last known orders or calculations. Descriptions below match the files on `main`. Open pull requests are listed separately and are not live until they merge.

## Contents

- [What is in this repo](#what-is-in-this-repo)
- [Script catalog](#script-catalog)
- [Highlighted scripts](#highlighted-scripts)
- [Congress Tape](#congress-tape)
- [Quick start: TradingView](#quick-start-tradingview)
- [Workflow](#workflow)
- [Open pull requests](#open-pull-requests)
- [Third-party credits and licenses](#third-party-credits-and-licenses)
- [Disclaimer](#disclaimer)

## What is in this repo

| Path | Purpose |
|------|---------|
| [`tradingview/source/`](tradingview/source/) | Current Pine source. Paste these files into TradingView. |
| [`tradingview/preview/`](tradingview/preview/) | Local HTML copy pages. Each page embeds an earlier snapshot of a script; the `.pine` files are the source of truth. |
| [`congress-tape/`](congress-tape/) | Congress Tape Next.js app (scaffold). |
| [`docs/`](docs/) | Congress Tape product notes, schema, nexus types, technical flags, and news packs. |

Several rating scripts import TradingView's published library `TradingView/TechnicalRating/3`. Pine Editor needs that library available when those files are saved.

## Script catalog

### Bob's scripts

| File | Type | Pine | Summary |
|------|------|------|---------|
| [`TRSv550.pine`](tradingview/source/TRSv550.pine) | Strategy | v6 | Current Technical Ratings strategy. Enters when the combined score crosses the strong bound (default ±0.5). Exit modes: ATR, Fixed $, or Off. Dashboard last row reads `Ver / v550`. |
| [`TRSv549.pine`](tradingview/source/TRSv549.pine) | Strategy | v6 | Previous TRS revision. Same rating stack and exit modes; orders in this file are unchanged. No `Ver` row and no script alerts. |
| [`Risk_OnOffv2.pine`](tradingview/source/Risk_OnOffv2.pine) | Indicator | v6 | Current market-regime pane. RISK ON above +Thr, RISK OFF below −Thr, otherwise NEUTRAL. Flips and alerts wait for the confirmed bar. Places no orders and does not feed TRSv550. |
| [`Risk_OnOff.pine`](tradingview/source/Risk_OnOff.pine) | Indicator | v6 | Prior regime revision. Same ON / OFF / NEUTRAL rule. Calculations in this file are unchanged; use v2 on the chart. |
| [`LinReg_Channel.pine`](tradingview/source/LinReg_Channel.pine) | Indicator | v6 | Residual-σ linear regression channel (default length 100, deviation 2) with heatmap, middle-right slope panel, break freeze, and optional fibs / projection. Alerts on `main` are `alertcondition`s and are not gated on bar close. |
| [`Supertrend.pine`](tradingview/source/Supertrend.pine) | Indicator | v6 | Guarded ATR trailing band. Defaults: `hl2`, factor 3, ATR length 7. Flips only out of the opposite trend. Buy / Sell marks wait for the confirmed bar. Dashboard is fixed at top right and shows Trend, Band, and ATR. |
| [`Technicals_Strategy.pine`](tradingview/source/Technicals_Strategy.pine) | Strategy | v6 | Lightly hardened copy of TradingView's Technical Ratings Strategy sample. Long when flat and the rating is above the bound; short when flat and below −bound. Archive of the sample TRSv549 and TRSv550 were built from. |

### Third-party and sample files

These copies keep the original license headers. Calculation logic in each file is unchanged. Chart use is noted in the credits table.

| File | Type | Pine | Author | Summary |
|------|------|------|--------|---------|
| [`Linear_Regression_Channel_LonesomeTheBlue.pine`](tradingview/source/Linear_Regression_Channel_LonesomeTheBlue.pine) | Indicator | v4 | LonesomeTheBlue | Residual-σ channel, Fibonacci levels, broken-channel freeze, and slope arrows. Source math for LinReg Channel. |
| [`Linear_Regression_Channel_ChartPrime.pine`](tradingview/source/Linear_Regression_Channel_ChartPrime.pine) | Indicator | v5 | ChartPrime | Regression bands with a smoothed high-low width, bar heatmap, optional projection, and pivot-break marks. Visual ideas used in LinReg Channel. |
| [`Auto_Chart_Patterns_Trendoscope.pine`](tradingview/source/Auto_Chart_Patterns_Trendoscope.pine) | Indicator | v6 | Trendoscope Pty Ltd | Zigzag scan for channels, wedges, and triangles. Overlay companion; it does not feed TRSv550 or LinReg Channel. |
| [`SL_TP_Dollars_adolgov.pine`](tradingview/source/SL_TP_Dollars_adolgov.pine) | Strategy | v4 | adolgov | Dollar stop / target converted to ticks. Reference for the Fixed $ exit in TRSv549 and TRSv550. |
| [`Technicals_Strategy_original.pine`](tradingview/source/Technicals_Strategy_original.pine) | Strategy | v6 | TradingView sample | Unmodified stock Technical Ratings Strategy sample. Strong bound is fixed at 0.5. Entries are not limited to a flat position. |

### HTML previews

| File | What it opens |
|------|----------------|
| [`tradingview/preview/TRSv549-view.html`](tradingview/preview/TRSv549-view.html) | Copy page titled TRSv549 |
| [`tradingview/preview/LinReg_Channel-view.html`](tradingview/preview/LinReg_Channel-view.html) | Copy page titled LinReg Channel |
| [`tradingview/preview/Risk_OnOff-view.html`](tradingview/preview/Risk_OnOff-view.html) | Copy page titled Risk On/Off |
| [`tradingview/preview/Technicals_Strategy-view.html`](tradingview/preview/Technicals_Strategy-view.html) | Copy page titled Technical Ratings Strategy |
| [`tradingview/preview/both-scripts-view.html`](tradingview/preview/both-scripts-view.html) | Combined copy page for Risk On/Off, TRSv549, and Technical Ratings Strategy |

Open a preview in a browser and use **Copy script** if that is convenient. Then compare the paste against the matching file in [`tradingview/source/`](tradingview/source/), because the HTML snapshots lag the current Pine.

## Highlighted scripts

### TRSv550 and TRSv549

TRSv550 is the live Technical Ratings strategy. It reads TradingView's official moving-average and oscillator stack (`rating.calcRatingAll()`), then trades the selected score (`All`, `MAs`, or `Oscillators`). A new long needs the score above `+Strong Bound`; a new short needs it below `−Strong Bound`. Default bound is ±0.5. Entries fire only while flat. **Longs Only** and **Shorts Only** are both off by default; turning both on stops the script.

**Close on Opposite Consensus** is on by default. With Longs Only also on, a long is closed when the score falls below `−Thr`, and the strategy stays flat rather than reversing into a short.

Exit Mode defaults to ATR (stop 2× ATR, target 3× ATR, trailing stop on). Fixed $ converts a dollar distance to ticks with the adolgov formula `money / pointvalue / abs(qty) / mintick`. Off leaves the trade open until an opposite-consensus close.

v550 changes relative to TRSv549, all present in the source:

- Stop and target arm on the entry bar.
- ATR used for those exits is frozen at entry.
- A higher Indicator Timeframe uses the previous confirmed bar of that timeframe.
- Cooldown counts from the last exit as well as the last entry (default 3 bars, on).
- Invalid trail settings stop the script (`runtime.error`) instead of trading a config that cannot engage.
- Order `alert_message` text, plus `alert()` calls for entries, flips, exits, a score-near-bound warning, a score-turned-negative warning, and proximity to the frozen stop or target.

Strategy defaults in `strategy()`: 25% of equity, $10,000 initial capital, 0.05% commission, fill on the signal bar's close, slippage 0. Fill-on-close and slippage are const in `strategy()`. The dashboard shows Score, MAs, Osc, Pos, Exit, Thr, Win%, Side, and Ver. Win% is the share of closed trades on the current chart that made money; it is display-only and reads `n/a` until one trade has closed. After Save, the last row should read `Ver / v550`. The table is rebuilt when the chart timeframe or Indicator Timeframe changes, so the current panel stays on the chart after that switch.

TRSv549 keeps the earlier order logic: live ATR, cooldown from the last entry only, chart-timeframe ratings with `lookahead_off`, and no `alert()` channel. Keep it for comparison.

Use regular candles. Heikin Ashi and other non-standard chart types change the series these strategies measure and can make the Strategy Tester unrealistic.

### Risk On/Off

Risk On/Off v2 is a separate pane for market regime. Intended chart: SPY weekly, **Rating Timeframe** left blank so the score is the chart's own bars. A higher timeframe uses the previous confirmed bar.

Regime is RISK ON when the score is above `+Strong Bound`, RISK OFF below `−Strong Bound`, otherwise NEUTRAL. The optional weak band only colors the pane; it does not change ON / OFF. The indicator places no orders and does not feed TRSv550.

v2 waits for the confirmed bar before arrows and alerts. One `alert()` names the new regime, including Neutral. Named `alertcondition`s cover Risk ON, Risk OFF, Risk Neutral, and Score near bound.

Risk On/Off (v1) uses the same regime rule. Its arrows can paint on a live tick, and its alerts are Risk ON, Risk OFF, and a combined Regime Flip. Use v2 on the chart.

### Linear Regression Channel

LinReg Channel fits a regression over the last `Length` bars (default 100) and draws bands at residual standard deviation × `Deviation` (default 2). Slope comes from `ta.linreg`. The midline is the regression; the half-width is residual σ × Dev.

The panel sits at the middle of the right edge and reports:

- **Slope** — UP, DOWN, or FLAT
- **Accel** — accelerating or slowing in that direction
- **σ** — residual standard deviation in price
- **Pos** — where the close sits from the lower band (0%) to the upper band (100%). This is channel position, not a strategy position.
- **Len** / **Dev**
- **Break** — IN, LOW (up slope and close under the lower band), or HIGH (down slope and close over the upper band)
- **Side** — close versus the midline: ABOVE, BELOW, or ON

Defaults draw the extended channel, soft fill, bar heatmap, slope arrow, broken-channel freeze, and pivot marks. Fibonacci levels and the shorter-window future projection stay off until turned on.

Alerts (`alertcondition`): Channel Broken, Up Trend, Down Trend, Pivot Break Low, Pivot Break High. On `main` those conditions are not gated on `barstate.isconfirmed`, so a live bar can arm them before the close.

Channel math, Fibonacci spacing, break freeze, and the accelerating / flattening arrows follow LonesomeTheBlue. Heatmap coloring, future projection, and pivot-break marks follow ChartPrime. Those two source files stay unchanged. ChartPrime's own bands use a smoothed high-low width, so its edges will not match this residual-σ channel.

### Supertrend

Supertrend plots a guarded ATR trailing band: source ± factor × ATR. Defaults are the 3 × 7 line (`hl2`, factor 3, ATR length 7) noted in the script header after Rajandran R, marketcalls.in. Wilder (RMA) ATR is the default; SMA is optional.

The lower band ratchets up only while the prior close is above it. The upper band ratchets down only while the prior close is below it. From a downtrend, a close through the prior upper band flips up. From an uptrend, a close through the prior lower band flips down. The line breaks on a flip so the old band does not connect to the new one. Until the first break, the trend starts up.

Buy and Sell share one switch. The circle and the label draw together, and both wait for the confirmed bar. The line and the dashboard follow the live bar, so they can still move until that bar closes. The dashboard is fixed at the top right and shows Trend (UP / DOWN), Band, and ATR method plus value. `main` has no Table Position input.

Alerts: Supertrend Buy, Supertrend Sell, and Supertrend Direction Change. Each condition stays false until the bar is confirmed. Direction Change is the same bar as Buy or Sell. Create the named condition on **Once Per Bar Close**, or one alert on **Any alert() function call**. Arming both sends two alerts.

### Technicals Strategy

Technicals Strategy is the hardened TradingView sample: fill on close, 5% of equity, $10,000 capital, 0.05% commission, entries only while flat, and an opposite-bound close. ATR exits, when on, use a 3× ATR stop, trail activation at 5× ATR, and trail offset 2× ATR. There is no dashboard. It does not share state with TRSv550.

## Congress Tape

[`congress-tape/`](congress-tape/) is a Next.js App Router app for exploring public disclosures. The product goal is one blotter for two channels: Congress STOCK Act Periodic Transaction Reports (PTRs) and, later, SEC Form 4 insider transactions, organized by ticker, member, insider, committee, and theme, with a sortable Explorer and nexus links.

The current tree is a scaffold:

- SQLite + Drizzle schema
- Rare Earths theme seeded with `USAR`, `MP`, and `UUUU`
- Sample rows: historical-style MP / UUUU disclosures plus one fictional USAR row for UI wiring
- Routes for themes, Explorer, ticker, member, committee (stub), nexus (stub), and news (stub)
- `npm run ingest` is a stub; House / Senate PTR ingest and Form 4 ingest are not wired yet

```bash
cd congress-tape
npm install
npm run db:seed
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000). App notes: [`congress-tape/README.md`](congress-tape/README.md). Product docs: [`docs/CONGRESS_TAPE.md`](docs/CONGRESS_TAPE.md), [`docs/SCHEMA.md`](docs/SCHEMA.md), [`docs/NEXUS.md`](docs/NEXUS.md), [`docs/TECHNICAL_FLAGS.md`](docs/TECHNICAL_FLAGS.md), [`docs/NEWS.md`](docs/NEWS.md).

## Quick start: TradingView

1. Open a chart in [TradingView](https://www.tradingview.com/) and switch the chart type to regular candles.
2. Open the Pine Editor, create a new script, and paste the full contents of the `.pine` file from [`tradingview/source/`](tradingview/source/).
3. Click **Save**, then **Add to chart**. For a strategy, open the Strategy Tester after it compiles.
4. Confirm the dashboard matches the file you meant to run. TRSv550's last row should read `Ver / v550`. Supertrend's table shows Trend, Band, and ATR. Risk On/Off v2's table shows Regime, Score, MAs, Osc, Source, and Thr.
5. For market regime, open SPY on a weekly chart and leave Risk On/Off v2's Rating Timeframe blank.
6. Create alerts from the chart's alert dialog:
   - **TRSv550** — choose **Order fills and alert() function calls** (or create the fill channel and the `alert()` channel separately). Order-fill text is each order's `alert_message`. A score-below-zero warning does not close a trade.
   - **Risk On/Off v2** — **Any alert() function call**, or the named conditions Risk ON, Risk OFF, Risk Neutral, and Score near bound. Prefer **Once Per Bar Close**.
   - **Supertrend** — a named condition on **Once Per Bar Close**, or one alert on **Any alert() function call**.
   - **LinReg Channel** — the named conditions Channel Broken, Up Trend, Down Trend, Pivot Break Low, and Pivot Break High. On `main` those conditions can fire on a live bar; prefer **Once Per Bar Close** in the alert dialog if you want the close.
   - **TRSv549** — this revision has no `alert()` or `alertcondition` calls.

Rating scripts that `import TradingView/TechnicalRating/3` need that library available in the Pine Editor. Auto Chart Patterns imports Trendoscope libraries listed in its header.

## Workflow

Bob builds, reviews, and iterates on this repository with Grok Build and Grok Bot. A typical pass is: read the current Pine or app code, change one script or note, check the dashboard and alert behavior against the file header, and keep the prior revision in the tree when a new version lands. Chart checks stay on regular candles so the series under test match what the Strategy Tester and the indicators actually measure.

## Open pull requests

These pull requests are open against `main`. Their behavior is upcoming work. Paste the files on `main` unless you are reviewing the pull request itself.

| PR | Status | What it proposes | Live on `main`? |
|----|--------|------------------|-----------------|
| [#8 LinReg RMS and confirmed alerts](https://github.com/brampy/rampy-markets/pull/8) | Open | LinReg Channel Rev 1.2: residual σ measured on the drawn regression line, alerts gated on `barstate.isconfirmed`, Dashboard Position (default Bottom Right), and a Rev row. | No. `main` still uses the 2026-11-23 LinReg file: middle-right panel, eight rows, alerts not gated on bar close. |
| [#7 Supertrend Table Position](https://github.com/brampy/rampy-markets/pull/7) | Open | Adds a Table Position input to the Supertrend dashboard. Default stays Top Right. Band math, signals, and alerts stay the same. | No. `main` keeps the Supertrend table fixed at top right. |
| [#1 TRSv549 weekly backtest on SPY](https://github.com/brampy/rampy-markets/pull/1) | Open | Adds a `backtests/` write-up and scripts for a historical SPY weekly study of TRSv549 and Risk OFF. Pine files in that pull request are unchanged. | No. `main` has no `backtests/` directory. This README does not quote results from that open pull request. |

Merged work already on `main` includes TRSv550 and Risk On/Off v2 ([#2](https://github.com/brampy/rampy-markets/pull/2)), const TRSv550 `strategy()` args ([#3](https://github.com/brampy/rampy-markets/pull/3)), the TRSv550 dashboard rebuild across timeframe changes ([#4](https://github.com/brampy/rampy-markets/pull/4)), the guarded Supertrend ([#5](https://github.com/brampy/rampy-markets/pull/5)), and the Supertrend dashboard trim to Trend / Band / ATR ([#6](https://github.com/brampy/rampy-markets/pull/6)).

## Third-party credits and licenses

Original headers stay in each third-party file. Bob's combined or hardened scripts credit those sources in their own headers.

| Work | File in this repo | Author | License | Role here |
|------|-------------------|--------|---------|-----------|
| Linear Regression Channel | [`Linear_Regression_Channel_LonesomeTheBlue.pine`](tradingview/source/Linear_Regression_Channel_LonesomeTheBlue.pine) | LonesomeTheBlue | [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/) | Residual-σ channel math, Fibonacci levels, broken-channel freeze, and slope arrows used by LinReg Channel. |
| Linear Regression Channel | [`Linear_Regression_Channel_ChartPrime.pine`](tradingview/source/Linear_Regression_Channel_ChartPrime.pine) | ChartPrime | [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/) | Heatmap, future projection, and pivot-break marks used by LinReg Channel. ChartPrime's band width is a smoothed high-low range, which LinReg Channel does not copy. |
| Auto Chart Patterns | [`Auto_Chart_Patterns_Trendoscope.pine`](tradingview/source/Auto_Chart_Patterns_Trendoscope.pine) | Trendoscope Pty Ltd, Trendoscope® | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) | Companion overlay. Pattern logic unchanged. Non-commercial share-alike terms apply to this file. |
| Stop loss and Take Profit in $$ | [`SL_TP_Dollars_adolgov.pine`](tradingview/source/SL_TP_Dollars_adolgov.pine) | adolgov | [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/) | Dollar-to-ticks exit math used by the Fixed $ mode in TRSv549 and TRSv550. Sample entries are a 14/28 SMA cross so the exit plots have a position to measure. |
| Technical Ratings Strategy | [`Technicals_Strategy_original.pine`](tradingview/source/Technicals_Strategy_original.pine) | TradingView sample | No license header in the file | Unmodified sample. Hardened copy: [`Technicals_Strategy.pine`](tradingview/source/Technicals_Strategy.pine). |
| TechnicalRating library | imported as `TradingView/TechnicalRating/3` | TradingView | TradingView library terms | Official MA + oscillator rating stack used by TRSv549, TRSv550, Risk On/Off, Risk On/Off v2, Technicals Strategy, and the original sample. |
| Supertrend 3 × 7 defaults | noted in [`Supertrend.pine`](tradingview/source/Supertrend.pine) | Rajandran R, marketcalls.in | Credit in the script header | Default `hl2` / factor 3 / ATR 7 line. This file's guarded flip, confirmed-bar marks, and dashboard are Bob's implementation. |

This repository does not add a separate root license file. Third-party files remain under the licenses printed in those files.

## Disclaimer

These scripts, dashboards, previews, and Congress Tape pages are personal research and charting tools. They are not financial advice, trading advice, or a recommendation to buy or sell any security. Past or on-chart strategy results are not a promise of future results. Public STOCK Act and Form 4 disclosures are not evidence of illegal insider trading; filings may lag, amounts may be ranges, and any row should be checked against the original filing.
