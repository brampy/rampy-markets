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
| channel | text | `congress` \| `corporate` (default `congress` until Form 4 wired) |
| politician_id | text nullable FK | Congress only |
| insider_id | text nullable FK | Corporate Form 4 person |
| ticker | text | |
| side | text | `purchase` \| `sale` \| `exchange` \| `unknown` |
| amount_range_low | int nullable | Congress USD band low |
| amount_range_high | int nullable | Congress USD band high |
| amount_midpoint | int nullable | Congress est. midpoint |
| shares | real nullable | Form 4 share count |
| price_per_share | real nullable | Form 4 |
| traded_on | text | ISO date |
| filed_on | text | ISO date |
| lag_days | int | filed_on - traded_on |
| filing_url | text | PTR or EDGAR accession |
| raw_description | text | |
| source | text | `house` \| `senate` \| `edgar_form4` \| `seed` |
| created_at | text | |

### `insiders` (corporate Form 4 actors)
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | e.g. `cik-0001234567-personhash` |
| name | text | |
| cik | text nullable | person or issuer link |
| relationship | text | officer / director / 10% / other |
| issuer_ticker | text | primary issuer if known |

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

## Technical flags (planned)

See [`TECHNICAL_FLAGS.md`](TECHNICAL_FLAGS.md). Prefer a snapshot table so charts don’t rewrite history.

### `tech_snapshots`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | |
| transaction_id | text FK | |
| as_of | text | ISO date (`traded_on` or `filed_on`) |
| as_of_kind | text | `trade` \| `file` |
| close | real | |
| sma50 | real nullable | |
| sma200 | real nullable | |
| high_52w | real nullable | |
| low_52w | real nullable | |
| dist_52w_high_pct | real nullable | |
| atr14 | real nullable | |
| rvol_20 | real nullable | volume / 20d avg |
| rsi14 | real nullable | |
| flags_json | text | boolean/enum bag: `near_52w_high`, `breakout_20d`, … |
| post_return_5d | real nullable | filled when +5 sessions exist |
| post_return_20d | real nullable | |
| computed_at | text | |

### Indexes (tech)
- `tech_snapshots(transaction_id, as_of_kind)`
- optional generated / app filters on common flags via JSON or denormalized bool columns later

## News aggregator (planned)

See [`NEWS.md`](NEWS.md). Separate section from the blotter; **opt-in sources** and packs.

### `news_sources`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | e.g. `dod-press`, `usar-ir` |
| name | text | display |
| source_type | text | `rss` \| `atom` \| `gov` \| `edgar_8k_headline` \| `manual` \| `api` |
| feed_url | text nullable | RSS/Atom/API endpoint |
| homepage_url | text nullable | |
| enabled_default | int | 0/1 intranet default |
| notes | text | |

### `news_source_packs`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | e.g. `rare-earths-default`, `policy-only` |
| name | text | |
| theme_id | text nullable | optional binding |
| description | text | |

### `news_pack_sources`
| pack_id | source_id |

### `news_articles`
| Column | Type | Notes |
|--------|------|--------|
| id | text PK | hash of canonical url |
| source_id | text FK | |
| title | text | |
| url | text | |
| published_at | text | ISO |
| fetched_at | text | |
| snippet | text nullable | |
| tickers_json | text | JSON string array |
| theme_ids_json | text | JSON string array |
| event_hint | text nullable | `hearing` \| `funding` \| `mna` \| … |

### Indexes (news)
- `news_articles(published_at)`
- `news_articles(source_id, published_at)`

## Explorer crosstab (app layer)

Pivot in memory or SQL `GROUP BY` over filtered `transactions` joined to politicians / theme_tickers / committee_members. No separate pivot table required for MVP. Nexus crosstab: Theme × nexus_type counts from `nexus_hits`.
