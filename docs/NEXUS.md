# Nexus analysis — Congress Tape

**Nexus** = a scored, explainable link between a disclosure (or cluster of disclosures) and an external fact: committee jurisdiction, legislation, agency action, corporate event, or peer trading.

This is **pattern surfacing for research**, not a finding of illegal insider trading. Always show evidence links and confidence.

## Why it matters

Raw blotters answer “who traded what.” Nexuses answer “**why might this matter together?**” — e.g. Armed Services member buys `USAR` days before a CHIPS/REE hearing; three senators buy `MP` in the same week; Commerce funding news for `USAR` while related names move.

## Nexus types (v1 catalog)

| Type | Edge | Example |
|------|------|---------|
| `committee_jurisdiction` | member ∈ committee whose jurisdiction covers ticker/theme | Natural Resources member ↔ mining/REE ticker |
| `cluster_peers` | ≥2 members trade same ticker within N days | Three House buys in `MP` within 7 days |
| `bill_proximity` | trade within ±W days of bill intro/markup/vote tagged to theme | Critical minerals bill markup ↔ `ALB`/`MP` trades |
| `agency_action` | trade near DoD/DoC/DOE announcement affecting issuer | Commerce–USAR funding window ↔ REE tape |
| `corporate_event` | trade near earnings, M&A, PIPE, facility announce | Serra Verde deal window ↔ `USAR` |
| `supply_chain` | trade in name economically linked to focus ticker | `MP` / magnet OEMs / defense primes around REE policy |
| `late_filing` | lag_days high **and** another nexus fires | Late PTR + committee overlap (priority review) |
| `executive_conflict` | curated news/ethics items (manual or watchlist) | Cantor/Commerce–USAR coverage linked on ticker page |

## Scoring (keep simple)

Each nexus instance gets:

- **confidence** `low | medium | high` — based on data completeness (roster match vs fuzzy news tag)
- **strength** 0–100 — timing tightness, size band, # of members, committee relevance
- **evidence[]** — filing URLs, bill URLs, news URLs, committee IDs

UI sorts by strength; never auto-label “insider.”

## UX surfaces

1. **Trade row → Nexuses** — expandable “possible links” on Explorer  
2. **`/nexus` feed** — newest / strongest across themes  
3. **Ticker / Member / Theme** — “Active nexuses” panel  
4. **Crosstab preset** — Theme × Nexus type counts  

## Data inputs beyond PTRs

| Source | Use |
|--------|-----|
| Committee memberships (Congress.gov / clerk) | `committee_jurisdiction` |
| Bills + actions (Congress.gov API) | `bill_proximity` + theme tags |
| Curated event calendar (manual CSV ok) | agency / corporate events for Rare Earths first |
| Same DB transactions | `cluster_peers`, `late_filing` |

## Intranet workflow

1. Theme dashboard shows nexus count this week  
2. Click through to evidence drawer  
3. Optional: save “watched nexus rules” (e.g. alert if `rare-earths` + `committee_jurisdiction` + lag>20)

## Guardrails (UI copy)

> Possible nexuses are automated associations from public data. They do not prove non-public information was used. Verify filings and primary sources.
