# Congress Tape

Personal / intranet STOCK Act disclosure explorer for **rampy-markets**.

## Quick start

```bash
cd congress-tape
npm install
npm run db:seed
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

| Script | Purpose |
|--------|---------|
| `npm run db:seed` | Create SQLite DB + Rare Earths theme + sample rows (`node scripts/seed.mjs`) |
| `npm run ingest` | Stub for House/Senate PTR ingest (not wired yet) |
| `npm run dev` | Next.js app |

## Routes

- `/` — theme list  
- `/themes/rare-earths` — theme dashboard  
- `/explorer` — sortable blotter (`?theme=&ticker=&member=`)  
- `/ticker/[ticker]` · `/member/[memberId]` · `/committee/[committeeId]` (stub)

## Data

SQLite file: `data/congress-tape.db` (gitignored).  
Schema: [`../docs/SCHEMA.md`](../docs/SCHEMA.md).  
Product: [`../docs/CONGRESS_TAPE.md`](../docs/CONGRESS_TAPE.md).

Seed includes historical **MP** / **UUUU** style rows plus one **fictional USAR** row for UI wiring — replace with real ingest.
