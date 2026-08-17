# Nexus analysis — Disclosure Tape

**Nexus** = a scored, explainable link between a disclosure (or cluster) and an external fact: committee jurisdiction, legislation, agency action, corporate event, peer trading, or **Congress ↔ corporate insider overlap**.

Channels in scope:

- `congress` — STOCK Act PTRs  
- `corporate` — SEC Form 4 (officers, directors, 10%+ owners)

This is **pattern surfacing for research**, not a finding of illegal insider trading. Always show evidence links and confidence.

## Why it matters

Raw blotters answer “who traded what.” Nexuses answer “**why might this matter together?**” — e.g. Armed Services member buys `USAR` days before a CHIPS/REE hearing; three senators buy `MP` in the same week; **CFO Form 4 cluster the same week as a Senate buy** in `USAR`; Commerce funding news while both channels light up.

## Nexus types (v1 catalog)

| Type | Edge | Example |
|------|------|---------|
| `committee_jurisdiction` | member ∈ committee whose jurisdiction covers ticker/theme | Natural Resources member ↔ mining/REE ticker |
| `cluster_peers` | ≥2 **Congress** members trade same ticker within N days | Three House buys in `MP` within 7 days |
| `cluster_corporate` | ≥2 Form 4 filers (or large clustered buys) same ticker within N days | Multiple officers buying `USAR` same week |
| `congress_corporate_coincident` | Congress PTR and Form 4 same ticker within ±W days | Senator purchase + director Form 4 buy in `MP` |
| `bill_proximity` | trade within ±W days of bill intro/markup/vote tagged to theme | Critical minerals bill markup ↔ `ALB`/`MP` trades |
| `agency_action` | trade near DoD/DoC/DOE announcement affecting issuer | Commerce–USAR funding window ↔ REE tape |
| `corporate_event` | trade near earnings, M&A, PIPE, facility announce | Serra Verde deal window ↔ `USAR` |
| `supply_chain` | trade in name economically linked to focus ticker | `MP` / magnet OEMs / defense primes around REE policy |
| `late_filing` | lag_days high **and** another nexus fires | Late PTR + committee overlap (priority review) |
| `executive_conflict` | curated news/ethics items (manual or watchlist) | Cantor/Commerce–USAR coverage linked on ticker page |

## Scoring (keep simple)

Each nexus instance gets:

- **confidence** `low | medium | high` — based on data completeness (roster match vs fuzzy news tag)
- **strength** 0–100 — timing tightness, size, # of actors, committee relevance, **cross-channel bonus** for `congress_corporate_coincident`
- **evidence[]** — PTR URLs, Form 4 accession URLs, bill URLs, news URLs, committee IDs

UI sorts by strength; never auto-label “insider” as illegal.

## UX surfaces

1. **Trade row → Nexuses** — expandable “possible links” on Explorer (show channel badges)  
2. **`/nexus` feed** — newest / strongest; filter by nexus type or channel  
3. **Ticker / Theme** — “Active nexuses” + dual-channel sparkline counts  
4. **Crosstab presets** — Theme × Nexus type; Theme × Channel; Ticker × Channel  

## Data inputs

| Source | Use |
|--------|-----|
| Committee memberships | `committee_jurisdiction` |
| Bills + actions (Congress.gov) | `bill_proximity` + theme tags |
| Curated event calendar | agency / corporate events (Rare Earths first) |
| News allowlist / packs | Weak evidence URLs; structured gov/IR → optional `events` ([`NEWS.md`](NEWS.md)) |
| Congress transactions | `cluster_peers`, `late_filing` |
| Form 4 transactions | `cluster_corporate`, `congress_corporate_coincident` |
| OHLCV + tech flags | Strength modifiers (`cluster_into_breakout`, `lag_already_moved`); see [`TECHNICAL_FLAGS.md`](TECHNICAL_FLAGS.md) |

## Technical context (not separate nexus types)

Most chart context is **flags on the trade**, not new nexus edges. Exceptions that *boost* existing nexuses:

- `cluster_*` + `breakout_20d` / `breakout_55d` → higher strength  
- `congress_corporate_coincident` + same side + same SMA regime → higher strength  
- `late_filing` + `lag_already_moved` → still show, but mark “price already moved”

## Intranet workflow

1. Theme dashboard: Congress flow **and** Form 4 flow this week  
2. Nexus feed prioritizes **cross-channel** hits on watched tickers  
3. Watched rules: e.g. alert if `rare-earths` + `congress_corporate_coincident`

## Guardrails (UI copy)

> Possible nexuses are automated associations from public data. They do not prove non-public information was used. Verify filings and primary sources.
