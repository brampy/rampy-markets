# Congress Tape — product brief

Personal / **intranet** STOCK Act disclosure explorer. Not a Quiver competitor: official filings, **your** themes, flexible grid.

## Goals

1. Ingest House + Senate Periodic Transaction Reports (PTRs).
2. **Explorer** — sortable columns, filters, crosstab/pivot, CSV export, saved view URLs.
3. Navigation entry points: **Theme → Ticker / Member / Committee** (pre-filtered Explorer).
4. Every row links to the **original filing**. Copy: disclosures ≠ illegal insider trading.
5. **Nexus analysis** — link trades to committees, bills, peer clusters, agency/corporate events (see [`NEXUS.md`](NEXUS.md)).

## MVP (this scaffold)

- [x] Schema (SQLite + Drizzle)
- [x] Seed sample rows + Rare Earths theme
- [x] Explorer page (sort + filter stub)
- [x] Theme dashboard stub (Rare Earths)
- [x] Ticker / Member route stubs
- [x] Nexus product note ([`NEXUS.md`](NEXUS.md)) + `/nexus` stub
- [ ] Real House Clerk / Senate eFD ingest
- [ ] Committee roster + jurisdiction mapping
- [ ] Crosstab pivot UI
- [ ] Nexus detectors (cluster, committee, bill proximity)
- [ ] Saved views + alerts
- [ ] Auth / Tailscale-only deploy

## Themes (v1 seed)

| Theme | Seed tickers |
|-------|----------------|
| Rare Earths / magnets | `USAR`, `MP`, `UUUU` |
| Critical minerals (later) | `ALB`, `LAC`, … |
| Defense (later) | `LMT`, `RTX`, … |

## Sources (production ingest)

- House: disclosures-clerk.house.gov financial disclosure / PTR feeds
- Senate: efts.senate.gov / eFD PTR exports
- Do **not** scrape Quiver / Unusual Whales as primary source

## Legal / trust footer (show in UI)

Public STOCK Act disclosures. Amounts are ranges. Lag up to ~45 days. Not investment advice. Parsing may err — verify via filing URL.
