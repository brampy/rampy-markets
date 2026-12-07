# rampy-markets

Market tools and research by Bob Rampy, a retired IT professional in Glendale, Arizona. He builds and maintains this repository with a team of Grok Bot agents — including a markets bot that monitors indicators, backtests, and runs a weekly-SPY paper trial — plus Grok Build and Cursor for the code.

This repo holds TradingView Pine scripts (his own work and credited third-party sources) and **Congress Tape**, a Next.js app for exploring public congressional and corporate insider disclosures.

## Bob's scripts

These live in [`tradingview/source/`](tradingview/source/). Use the current version on the chart unless you need the prior revision for comparison.

- **[TRSv550](tradingview/source/TRSv550.pine)** (current) — A Technical Ratings strategy built on TradingView's official moving-average and oscillator stack. It enters when the combined score crosses a strong bound (default ±0.5), with exit modes ATR, Fixed $ (adolgov money-to-ticks), or Off, plus filters, cooldowns, and alerts. A **Longs Only** input (off by default) disables shorts; with **Close on Opposite Consensus** on (the default), a long is sold when the score falls below −Thr, leaving the position flat (cash) rather than reversing into a short. Use regular candles only.

- **[TRSv549](tradingview/source/TRSv549.pine)** — The previous revision. Same rating stack and exit modes; its orders are left unchanged. TRSv550 adds entry-bar stop/TP arming, ATR frozen at entry, confirmed higher-timeframe ratings, cooldown from the last exit as well as the last entry, and a version row on the dashboard.

- **[Risk On/Off v2](tradingview/source/Risk_OnOffv2.pine)** — A market-regime indicator. It does not place orders and does not feed TRSv550. Intended use is SPY weekly with the rating timeframe left blank. Regime is RISK ON when the score is above +Thr, RISK OFF below −Thr, otherwise NEUTRAL. v2 waits for the confirmed bar before flips and alerts, and uses the previous confirmed bar for a higher timeframe.

- **[Risk On/Off](tradingview/source/Risk_OnOff.pine)** (v1) — The prior revision. Its calculations are unchanged; use v2 on the chart.

- **[LinReg Channel](tradingview/source/LinReg_Channel.pine)** — A residual-σ linear regression channel (default length 100, deviation 2), built from LonesomeTheBlue's channel math and ChartPrime's heatmap, projection, fibs, break freeze, and pivot marks. Those two source files are left unchanged. The panel reports slope, acceleration, residual σ, where the close sits in the channel, and breaks against the slope.

- **[Technicals Strategy](tradingview/source/Technicals_Strategy.pine)** — A lightly hardened copy of TradingView's Technical Ratings Strategy sample, which TRSv549 and TRSv550 were built from. It goes long when flat and the rating is above the bound, and short when flat and the rating is below −bound. It does not share state with TRSv550.

- **[Supertrend](tradingview/source/Supertrend.pine)** — A Supertrend indicator with a guarded ATR trailing band (source ± factor × ATR). Defaults are the 3 × 7 line (hl2, factor 3, ATR length 7; Rajandran R, marketcalls.in). It flips only out of the opposite state: from a downtrend, a close through the prior upper band flips up; from an uptrend, a close through the prior lower band flips down. Buy and Sell marks wait for the confirmed bar.

## Congress Tape

[`congress-tape/`](congress-tape/) is a Next.js (App Router) personal/intranet disclosure explorer. It is meant to put two public channels on one blotter: Congress STOCK Act Periodic Transaction Reports (PTRs) and, later, SEC Form 4 insider transactions, organized by ticker, member, insider, committee, and theme, with a sortable Explorer and nexus links.

The current tree is a scaffold: SQLite + Drizzle schema, a Rare Earths theme with sample rows, and Explorer / theme / ticker / member route stubs. House/Senate PTR ingest and Form 4 ingest are not wired yet. Seed data includes historical-style MP / UUUU rows plus one fictional USAR row for UI wiring.

```bash
cd congress-tape
npm install
npm run db:seed
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000). See the app [`README`](congress-tape/README.md) and [`docs/CONGRESS_TAPE.md`](docs/CONGRESS_TAPE.md), [`docs/SCHEMA.md`](docs/SCHEMA.md), [`docs/NEXUS.md`](docs/NEXUS.md), [`docs/TECHNICAL_FLAGS.md`](docs/TECHNICAL_FLAGS.md), and [`docs/NEWS.md`](docs/NEWS.md).

## Third-party scripts

These files are included as references or companions. Original license headers are kept intact. Pattern and calculation logic in these copies is unchanged.

| File | Author | License | Notes |
|------|--------|---------|-------|
| [`Linear_Regression_Channel_ChartPrime.pine`](tradingview/source/Linear_Regression_Channel_ChartPrime.pine) | ChartPrime | [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/) | Source for heatmap, projection, fibs, break freeze, and pivot marks in LinReg Channel. Use LinReg_Channel on the chart. |
| [`Linear_Regression_Channel_LonesomeTheBlue.pine`](tradingview/source/Linear_Regression_Channel_LonesomeTheBlue.pine) | LonesomeTheBlue | [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/) | Source for the residual-σ channel math in LinReg Channel. Use LinReg_Channel on the chart. |
| [`Auto_Chart_Patterns_Trendoscope.pine`](tradingview/source/Auto_Chart_Patterns_Trendoscope.pine) | Trendoscope Pty Ltd | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) | Scans zigzags for channels, wedges, and triangles and draws them on the chart. It does not feed TRSv550 or LinReg. Keep it as an overlay beside those two. |
| [`SL_TP_Dollars_adolgov.pine`](tradingview/source/SL_TP_Dollars_adolgov.pine) | adolgov | [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/) | Reference for the Fixed $ exit in TRSv549 and TRSv550 (dollar distance converted to ticks). |
| [`Technicals_Strategy_original.pine`](tradingview/source/Technicals_Strategy_original.pine) | TradingView sample | No license header in the file | Unmodified stock Technical Ratings Strategy sample. The hardened copy is Technicals_Strategy.pine. |

## Repository layout

| Path | Purpose |
|------|---------|
| [`tradingview/source/`](tradingview/source/) | Pine scripts |
| [`tradingview/preview/`](tradingview/preview/) | HTML chart previews |
| [`congress-tape/`](congress-tape/) | Congress Tape Next.js app |
| [`docs/`](docs/) | Product notes and data model for Congress Tape |

## Using the Pine scripts

1. Open a chart in [TradingView](https://www.tradingview.com/).
2. Open the Pine Editor and paste the contents of the `.pine` file you want to run.
3. Click Add to chart (or Save, then Add to chart).
4. Use regular candles. Heikin Ashi and other non-standard chart types change the series these scripts measure and can make the Strategy Tester unrealistic.

For TRSv550, the dashboard's last row should read Ver / v550 after you save, which confirms this file is the one on the chart. For market regime, open SPY on a weekly chart and leave Risk On/Off v2's Rating Timeframe blank.

## Disclaimer

These tools are for education and research only. They are not investment advice. Public disclosures in Congress Tape are not evidence of illegal insider trading; filings may lag, and any row should be checked against the original filing.
