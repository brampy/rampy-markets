# Disclosure Tape — product brief

Personal / **intranet** disclosure explorer. Two public channels in one blotter:

1. **Congress** — STOCK Act Periodic Transaction Reports (PTRs)  
2. **Corporate** — SEC **Form 4** (and related) insider transactions  

Not a Quiver competitor: official filings, **your** themes, flexible grid + **nexus** links across both channels.

## Goals

1. Ingest House + Senate PTRs **and** Form 4s for watched tickers/themes.
2. **Explorer** — sortable columns, filters, crosstab/pivot, channel filter (`congress` | `corporate` | both), CSV, saved URLs.
3. Navigation: **Theme → Ticker / Member (Congress) / Insider (corporate) / Committee**.
4. Every row links to the **original filing**. Copy: disclosures ≠ illegal insider trading.
5. **Nexus analysis** — committees, bills, peer clusters, **Congress ↔ corporate timing**, agency/corporate events ([`NEXUS.md`](NEXUS.md)).
6. **Technical flags** — 52w location, breakouts, RVOL, lag-already-moved, post-trade vs post-file returns ([`TECHNICAL_FLAGS.md`](TECHNICAL_FLAGS.md)).
7. **News aggregator** — separate feed, **tailored to specific sources / packs** ([`NEWS.md`](NEWS.md)).

## Why combine them

| Alone | Together |
|--------|----------|
| Congress tape = policy / oversight signal | Same ticker: senator buys + CFO sells (or both buy) in one window |
| Form 4 = company-level conviction / liquidity | Theme dashboard: policy cluster **and** C-suite cluster side by side |
| Easy to miss the other channel | Nexus `congress_corporate_coincident` surfaces overlap |

## MVP (this scaffold)

- [x] Schema (SQLite + Drizzle) — Congress-shaped; extend for Form 4 (see SCHEMA)
- [x] Seed sample Congress rows + Rare Earths theme
- [x] Explorer page (sort + filter stub)
- [x] Theme dashboard stub (Rare Earths)
- [x] Ticker / Member route stubs
- [x] Nexus product note + `/nexus` stub
- [x] Dual-channel product note (this file)
- [ ] Real House Clerk / Senate eFD ingest
- [ ] Form 4 ingest (SEC EDGAR / bulk) for theme tickers
- [ ] Unified Explorer `channel` column + filters
- [ ] Committee roster + jurisdiction mapping
- [ ] Crosstab pivot UI
- [ ] Nexus detectors (incl. Congress ↔ corporate)
- [ ] OHLCV + technical flag snapshots (trade/file as-of)
- [ ] News aggregator (`/news`) + source packs / allowlists
- [ ] Saved views + alerts
- [ ] Auth / Tailscale-only deploy

## Authoring / tooling note

Owner has **Adobe Dreamweaver**. That matters for:

| Good fit | Poor fit |
|----------|----------|
| Static HTML/CSS handouts, simple landing pages, exported tables | This app: **Next.js + React + TypeScript** (`congress-tape/`) |
| Editing markdown-adjacent static mirrors if we generate them | Live Explorer, Drizzle/SQLite, TanStack grid, nexus detectors |
| Visual tweak of a one-off HTML report | Day-to-day product development (prefer Cursor / VS Code + `npm run dev`) |

**Implication:** Disclosure Tape stays Next.js. Dreamweaver is available for optional static handouts later — **not a requirement** for MVP. No Dreamweaver workflow planned until asked.

## Themes (v1 seed)

| Theme | Seed tickers |
|-------|----------------|
| Rare Earths / magnets | `USAR`, `MP`, `UUUU` |
| Critical minerals (later) | `ALB`, `LAC`, … |
| Defense (later) | `LMT`, `RTX`, … |

## Sources (production ingest)

**Congress**

- House: disclosures-clerk.house.gov PTR feeds  
- Senate: efts.senate.gov / eFD PTR exports  

**Corporate**

- SEC EDGAR Form 4 (issuer CIK / ticker watchlist)  
- Prefer official EDGAR over scraping aggregator UIs  

Do **not** scrape Quiver / Unusual Whales as primary source.

## Legal / trust footer (show in UI)

Public STOCK Act and SEC Form 4 disclosures. Congress amounts are ranges; Form 4s are reported shares/prices. Filings may lag. Not investment advice. Disclosures ≠ illegal insider trading. Parsing may err — verify via filing URL.
