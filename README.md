# rampy-markets

Private Rampy workspace for market tools and research.

| Path | Purpose |
|------|---------|
| [`tradingview/`](tradingview/) | Pine scripts and previews |
| [`congress-tape/`](congress-tape/) | Intranet **Disclosure Tape** — Congress PTRs + (planned) Form 4s, themes, nexuses |
| [`docs/`](docs/) | Product notes and data model |

## Congress Tape (scaffold)

Intranet-oriented disclosure tracker: Congress STOCK Act + corporate Form 4s, **by ticker · member · insider · committee · theme**, with sortable Explorer and nexus links.

```bash
cd congress-tape
npm install
npm run db:seed
npm run dev
```

See [`docs/CONGRESS_TAPE.md`](docs/CONGRESS_TAPE.md), [`docs/SCHEMA.md`](docs/SCHEMA.md), [`docs/NEXUS.md`](docs/NEXUS.md), [`docs/TECHNICAL_FLAGS.md`](docs/TECHNICAL_FLAGS.md), and [`docs/NEWS.md`](docs/NEWS.md).
