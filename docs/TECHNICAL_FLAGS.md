# Technical flags — Disclosure Tape

**Technical flags** = chart / market-structure context attached to a disclosure (or nexus), so you can ask: *did this PTR / Form 4 land into strength, washout, compression, or a breakout?*

They are **overlays on public price/volume**, not signals that a disclosure is “informed.” Always show as-of date (prefer **trade date**; also show **file date** when lag is large).

## Why they fit this product

| Alone | With tape |
|--------|-----------|
| TA is direction/noise without *who* | Congress / Form 4 tells *who* and *channel* |
| Blotter is timing without *where on the chart* | Flags answer: buy into new highs vs bounce off lows |
| Easy to over-weight a late PTR | Lag + “already ran X%” de-prioritizes stale tape |

## Design rules

1. **As-of = `traded_on` by default**; secondary badge if `filed_on` price context differs a lot (post-lag chase).
2. Store **snapshot values** at detection time (OHLCV, ATR, etc.) so history doesn’t rewrite when the chart moves.
3. Keep flags **boolean or enum + one number** (e.g. `breakout_20d: true`, `dist_52w_high_pct: -4.2`) — easy Explorer filters.
4. Never auto-label “smart money”; UI copy stays neutral (“price context”).

## Flag catalog (v1)

### A. Location on the range

| Flag | Definition (default) | Why useful with disclosures |
|------|----------------------|-----------------------------|
| `near_52w_high` | Close within X% of 52-week high (e.g. ≤5%) | Buys into strength / FOMO risk; sales near highs = distribution candidate |
| `near_52w_low` | Close within X% of 52-week low | Buys into washout vs sales into weakness |
| `mid_range` | Neither near high nor low | Neutral structure; less dramatic context |
| `dist_52w_high_pct` | (close − high52) / high52 | Continuous sort key for Explorer |
| `dist_52w_low_pct` | (close − low52) / low52 | Same |

### B. Trend / structure

| Flag | Definition | Why useful |
|------|------------|------------|
| `above_sma50` / `below_sma50` | Close vs 50-day SMA | Simple regime split for theme heatmaps |
| `above_sma200` / `below_sma200` | Close vs 200-day SMA | Longer-horizon bias (policy names often chop) |
| `sma50_above_sma200` | Golden-cross-style state | Trend confirmation context only |
| `hh_hl_20d` | Higher high + higher low vs prior 20d swing | Short structure up |
| `lh_ll_20d` | Lower high + lower low | Short structure down |

### C. Breakout / breakdown (event-style)

| Flag | Definition | Why useful |
|------|------------|------------|
| `breakout_20d` | Close > prior 20-session high | Disclosure into expansion |
| `breakdown_20d` | Close < prior 20-session low | Disclosure into failure |
| `breakout_55d` | Same for ~quarterly range | Better for slow policy names |
| `gap_up` / `gap_down` | Open vs prior close ≥ threshold (e.g. 2%) on trade day | News-day coincidence check |

### D. Volatility & compression

| Flag | Definition | Why useful |
|------|------------|------------|
| `atr_pctile_high` | ATR(14)/price in top quintile of lookback | Wide tape; size/meaning harder |
| `atr_pctile_low` | Bottom quintile | Coiled; breakouts more interesting with clusters |
| `bb_squeeze` | Bollinger bandwidth low vs history | Same idea, popular chart language |
| `inside_day` | Range inside prior day | Quiet day context |

### E. Volume

| Flag | Definition | Why useful |
|------|------------|------------|
| `rvol_high` | Volume ≥ K× 20d avg (e.g. 1.5–2×) on trade day | Participation with disclosure window |
| `rvol_low` | Volume ≤ 0.6× 20d avg | Thin tape; Form 4 share size may dominate |
| `up_day_rvol` | Up close + high RVOL | Demand day + buy disclosure |
| `down_day_rvol` | Down close + high RVOL | Supply day + sale disclosure |

### F. Momentum / mean-reversion (lightweight)

| Flag | Definition | Why useful |
|------|------------|------------|
| `rsi14_overbought` | RSI(14) ≥ 70 | Buy disclosures into stretched upside |
| `rsi14_oversold` | RSI(14) ≤ 30 | Buy into washout / sale into panic |
| `ext_sma20_pct` | Distance from 20-day SMA | Stretch meter without RSI dogma |

### G. Disclosure-relative (product-specific — high value)

These need **price series + transaction dates**; they are the best fit for this app.

| Flag | Definition | Why useful |
|------|------------|------------|
| `post_trade_return_5d` | Close[+5] / Close[trade] − 1 | Outcome after *reported* trade date |
| `post_file_return_5d` | Same from `filed_on` | What the market did after the world could see it |
| `lag_already_moved` | |abs(return from trade→file)| ≥ threshold | Stale PTR: move already happened |
| `file_chase` | Strong move between trade and file **and** late lag | Deprioritize “alpha”; still useful for ethics/review |
| `cluster_into_breakout` | Peer / Form 4 cluster **and** `breakout_*` | Nexus strength boost |
| `contra_tape` | Channel buy while `breakdown_*` or sale while `breakout_*` | Contrarian vs momentum context |
| `dual_channel_same_regime` | Congress + Form 4 same side while both `above_sma50` (or both below) | Reinforcing regime + `congress_corporate_coincident` |

## Defaults (tunable per theme)

| Param | Starter |
|-------|---------|
| Near 52w high/low | 5% |
| Breakout lookbacks | 20d, 55d |
| RVOL high | 1.8× |
| RSI OB/OS | 70 / 30 |
| Lag-already-moved | ≥8% abs move trade→file |
| Post-return windows | 1d, 5d, 20d |

Rare-earth / microcaps: widen ATR thresholds; prefer **55d** breakouts over noisy 20d.

## How flags attach in the product

1. **Explorer columns / filters** — `near_52w_high`, `rvol_high`, `breakout_20d`, `lag_already_moved`  
2. **Trade drawer** — mini strip: regime + 52w position + RVOL + post-trade / post-file returns  
3. **Nexus scoring** — optional strength modifiers (e.g. +cluster_into_breakout, −file_chase)  
4. **Theme dashboard** — count of buys into highs vs lows this week (Congress vs corporate)  
5. **Optional chart link** — deep-link TradingView with symbol + dated markers (trade vs file)

## Data inputs

| Source | Use |
|--------|-----|
| Daily OHLCV (Yahoo / Polygon / Stooq / your feed) | All price flags |
| Corporate actions adjust | Split-adjusted series required |
| `transactions.traded_on` / `filed_on` | As-of + lag flags |
| Nexus detectors | Cluster + breakout combo flags |

MVP: batch job after ingest — compute flags for new rows + refresh open post-return windows.

## Schema sketch

See [`SCHEMA.md`](SCHEMA.md) — `tech_snapshots` (or JSON column on `transactions`) storing flag enums + numeric context as-of `traded_on` / `filed_on`.

## Guardrails (UI copy)

> Technical flags describe public price and volume context around a disclosure date. They are not predictions and do not imply use of non-public information.
