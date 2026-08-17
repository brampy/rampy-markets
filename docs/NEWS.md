# News aggregator — Disclosure Tape

**Separate product surface** from the blotter and nexuses: a **source-tailored news feed** for watched themes and tickers. Disclosures answer *who traded*; news answers *what the world said around that window*.

Not a general “everything finance” river. Default posture: **opt-in sources**, theme/ticker scoping, and saved source packs.

## Goals

1. Aggregate headlines/articles from **configured sources only** (per user / per theme / global intranet defaults).
2. Filter by **theme**, **ticker**, **source**, **source pack**, date range, and keyword.
3. Link articles to tickers/themes so ticker pages and nexuses can show “nearby news.”
4. Prefer **RSS / Atom / official APIs / press wires** over scraping paywalled HTML.
5. Stay intranet-friendly: curated allowlists, no drive-by random blogs unless explicitly added.

## Why separate from Explorer / Nexus

| Surface | Job |
|---------|-----|
| Explorer | Disclosures (Congress + Form 4) |
| Nexuses | Structured links (committee, cluster, bill…) |
| Technical flags | Price/volume context on a trade |
| **News** | Narrative / catalyst context from **chosen** outlets |

News items may *feed* curated `events` or soft-evidence on nexuses later; the **News** UI itself stays a readable aggregator, not a second blotter.

## Source model

### Source types (v1)

| Type | Examples | Notes |
|------|----------|--------|
| `rss` | Company IR, agency feeds, niche REE/mining blogs you trust | Primary ingest path |
| `atom` | Same as RSS | |
| `gov` | Congress.gov, DoD/Commerce press, Federal Register search exports | Policy themes |
| `edgar_8k_headline` | Optional: 8-K titles for watched CIKs | Corporate catalysts (not Form 4) |
| `manual` | Paste / bookmark a URL into the DB | High-signal one-offs |
| `api` | Licensed wire if you have a key | Optional later |

### Tailoring (the product requirement)

| Scope | Behavior |
|-------|----------|
| **Global allowlist** | Intranet admin: approved sources only |
| **Theme packs** | e.g. Rare Earths → mining wire + DoD press + 3 IR feeds |
| **Ticker packs** | e.g. `USAR` → company IR + selected coverage domains |
| **Personal packs** | User enables/disables sources; saved as named pack (“Policy only”, “IR only”) |
| **Hard exclude** | Domains never shown even if they match keywords |

UI: multi-select sources + “Use pack: Rare Earths default” — never a forced mega-feed.

## Article fields (conceptual)

- title, url, published_at, fetched_at  
- source_id  
- summary / snippet (from feed when available)  
- tickers[] / theme_ids[] (tag rules + optional manual)  
- optional `event_hint` (earnings, funding, hearing, M&A) for nexus handoff  

## Tagging rules (keep boring)

1. Explicit ticker in title/summary → attach ticker  
2. Theme keyword lists (e.g. “rare earth”, “NdFeB”, “mine-to-magnet”) → theme  
3. Source already bound to a theme pack → inherit theme unless overridden  
4. Manual pin on ticker/theme page for misses  

No LLM required for MVP; optional later for summarization **after** source filter.

## UX surfaces

1. **`/news`** — main aggregator: chronological list, filters (sources, packs, theme, ticker)  
2. **Theme dashboard** — “News (your pack)” strip  
3. **Ticker page** — headlines tagged to that symbol  
4. **Trade / nexus drawer** — optional “±N days news” from enabled sources only  
5. **Source settings** — enable/disable, pack CRUD, test-fetch RSS  

## Relationship to nexus / events

- High-confidence, structured items (bill actions, agency releases) still belong in **`events`** when curated or parsed cleanly.  
- Raw headlines stay in **`news_articles`**.  
- Detectors may use news as **weak evidence** (URL in `evidence_json`) with low confidence unless source is `gov` / IR.

## Ingest notes

- Poll RSS on a schedule (e.g. 15–60 min); store URL hash for dedupe.  
- Respect robots/`noindex` where relevant; don’t mirror full paywalled body.  
- Store **link out** as primary UX; snippet only.  
- Rate-limit and backoff per host.

## Guardrails (UI copy)

> Headlines come only from sources you (or intranet admins) enabled. Aggregation may miss items or mis-tag tickers. Not investment advice. Prefer primary links.
