# Congress Tape — data model

SQLite via Drizzle. All money fields store STOCK Act **range bands**, plus optional midpoint estimate for sorting/aggregates (always labeled estimated).

## Tables

### `politicians`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | stable slug e.g. `suozzi-thomas` |
| bioguide_id | text nullable | |
| full_name | text | |
| chamber | text | `house` \| `senate` |
| party | text | `D` \| `R` \| `I` \| … |
| state | text | |
| active | int | 0/1 |

### `committees`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | e.g. `house-natural-resources` |
| name | text | |
| chamber | text | |
| jurisdiction_notes | text | free text for theme mapping |

### `committee_members`
| politician_id | committee_id | role (optional) |

### `assets`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | usually ticker uppercased |
| ticker | text | |
| name | text | |
| asset_type | text | `stock` \| `option` \| … |

### `themes`
| id | name | description |

### `theme_tickers`
| theme_id | ticker |

### `transactions`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | hash of filing+line or uuid |
| politician_id | text FK | |
| ticker | text | |
| side | text | `purchase` \| `sale` \| `exchange` \| `unknown` |
| amount_range_low | int | USD |
| amount_range_high | int | USD |
| amount_midpoint | int | (low+high)/2 for sorts |
| traded_on | text | ISO date |
| filed_on | text | ISO date |
| lag_days | int | filed_on - traded_on |
| filing_url | text | |
| raw_description | text | |
| source | text | `house` \| `senate` \| `seed` |
| created_at | text | |

### Indexes
- `transactions(ticker, traded_on)`
- `transactions(politician_id, traded_on)`
- `transactions(lag_days)`
- `theme_tickers(theme_id)`

## Nexus tables (planned)

See [`NEXUS.md`](NEXUS.md) for detector catalog.

### `events`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | |
| event_type | text | `bill` \| `agency` \| `corporate` \| `hearing` |
| title | text | |
| occurred_on | text | ISO date |
| tickers | text | JSON array or join table later |
| theme_id | text nullable | |
| url | text | |
| source | text | |

### `nexus_hits`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | |
| nexus_type | text | e.g. `cluster_peers`, `committee_jurisdiction` |
| transaction_id | text nullable FK | primary trade, if any |
| politician_id | text nullable | |
| ticker | text nullable | |
| theme_id | text nullable | |
| event_id | text nullable FK | |
| strength | int | 0–100 |
| confidence | text | `low` \| `medium` \| `high` |
| summary | text | one-line human explanation |
| evidence_json | text | URLs / IDs |
| detected_at | text | |

### Indexes (nexus)
- `nexus_hits(nexus_type, detected_at)`
- `nexus_hits(ticker, strength)`
- `nexus_hits(theme_id, strength)`

## Explorer crosstab (app layer)

Pivot in memory or SQL `GROUP BY` over filtered `transactions` joined to politicians / theme_tickers / committee_members. No separate pivot table required for MVP. Nexus crosstab: Theme × nexus_type counts from `nexus_hits`.
