# rampy-markets

Private Rampy workspace for market tools and research.

| Path | Purpose |
|------|---------|
| [`tradingview/`](tradingview/) | Pine scripts and previews |
| [`congress-tape/`](congress-tape/) | Personal / intranet Congress STOCK Act tape (Explorer + themes) |
| [`docs/`](docs/) | Product notes and data model |

## Congress Tape (scaffold)

Intranet-oriented disclosure tracker: **by ticker · by member · by committee · theme dashboards**, with a flexible sortable/crosstab Explorer.

```bash
cd congress-tape
npm install
npm run db:seed
npm run dev
```

See [`docs/CONGRESS_TAPE.md`](docs/CONGRESS_TAPE.md), [`docs/SCHEMA.md`](docs/SCHEMA.md), and [`docs/NEXUS.md`](docs/NEXUS.md).
