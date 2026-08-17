import Database from "better-sqlite3";
import { drizzle } from "drizzle-orm/better-sqlite3";
import fs from "node:fs";
import path from "node:path";
import {
  assets,
  committeeMembers,
  committees,
  politicians,
  themeTickers,
  themes,
  transactions,
} from "../src/db/schema";

function lagDays(tradedOn: string, filedOn: string): number {
  const t = Date.parse(tradedOn);
  const f = Date.parse(filedOn);
  return Math.max(0, Math.round((f - t) / 86_400_000));
}

function mid(low: number, high: number): number {
  return Math.round((low + high) / 2);
}

function main() {
  const dbPath = path.join(process.cwd(), "data", "congress-tape.db");
  fs.mkdirSync(path.dirname(dbPath), { recursive: true });
  if (fs.existsSync(dbPath)) fs.unlinkSync(dbPath);

  const sqlite = new Database(dbPath);
  sqlite.pragma("journal_mode = WAL");
  sqlite.pragma("foreign_keys = ON");

  sqlite.exec(`
    CREATE TABLE politicians (
      id TEXT PRIMARY KEY,
      bioguide_id TEXT,
      full_name TEXT NOT NULL,
      chamber TEXT NOT NULL,
      party TEXT NOT NULL,
      state TEXT NOT NULL,
      active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE committees (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      chamber TEXT NOT NULL,
      jurisdiction_notes TEXT
    );
    CREATE TABLE committee_members (
      politician_id TEXT NOT NULL REFERENCES politicians(id),
      committee_id TEXT NOT NULL REFERENCES committees(id),
      role TEXT,
      PRIMARY KEY (politician_id, committee_id)
    );
    CREATE TABLE assets (
      id TEXT PRIMARY KEY,
      ticker TEXT NOT NULL,
      name TEXT NOT NULL,
      asset_type TEXT NOT NULL DEFAULT 'stock'
    );
    CREATE TABLE themes (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      description TEXT
    );
    CREATE TABLE theme_tickers (
      theme_id TEXT NOT NULL REFERENCES themes(id),
      ticker TEXT NOT NULL,
      PRIMARY KEY (theme_id, ticker)
    );
    CREATE TABLE transactions (
      id TEXT PRIMARY KEY,
      politician_id TEXT NOT NULL REFERENCES politicians(id),
      ticker TEXT NOT NULL,
      side TEXT NOT NULL,
      amount_range_low INTEGER NOT NULL,
      amount_range_high INTEGER NOT NULL,
      amount_midpoint INTEGER NOT NULL,
      traded_on TEXT NOT NULL,
      filed_on TEXT NOT NULL,
      lag_days INTEGER NOT NULL,
      filing_url TEXT,
      raw_description TEXT,
      source TEXT NOT NULL DEFAULT 'seed',
      created_at TEXT NOT NULL
    );
    CREATE INDEX idx_tx_ticker_date ON transactions(ticker, traded_on);
    CREATE INDEX idx_tx_politician_date ON transactions(politician_id, traded_on);
    CREATE INDEX idx_tx_lag ON transactions(lag_days);
  `);

  const db = drizzle(sqlite);

  db.insert(politicians)
    .values([
      {
        id: "suozzi-thomas",
        fullName: "Thomas R. Suozzi",
        chamber: "house",
        party: "D",
        state: "NY",
        active: 1,
      },
      {
        id: "jacobs-christopher",
        fullName: "Christopher L. Jacobs",
        chamber: "house",
        party: "R",
        state: "NY",
        active: 0,
      },
      {
        id: "example-senator",
        fullName: "Example Senator (seed)",
        chamber: "senate",
        party: "R",
        state: "TX",
        active: 1,
      },
    ])
    .run();

  db.insert(committees)
    .values([
      {
        id: "house-natural-resources",
        name: "House Natural Resources",
        chamber: "house",
        jurisdictionNotes: "Mining, public lands, critical minerals oversight",
      },
      {
        id: "senate-armed-services",
        name: "Senate Armed Services",
        chamber: "senate",
        jurisdictionNotes: "Defense industrial base, magnets / REE supply chain interest",
      },
    ])
    .run();

  db.insert(committeeMembers)
    .values([
      {
        politicianId: "example-senator",
        committeeId: "senate-armed-services",
        role: "member",
      },
      {
        politicianId: "suozzi-thomas",
        committeeId: "house-natural-resources",
        role: "member",
      },
    ])
    .run();

  db.insert(assets)
    .values([
      { id: "USAR", ticker: "USAR", name: "USA Rare Earth", assetType: "stock" },
      { id: "MP", ticker: "MP", name: "MP Materials", assetType: "stock" },
      { id: "UUUU", ticker: "UUUU", name: "Energy Fuels", assetType: "stock" },
    ])
    .run();

  db.insert(themes)
    .values({
      id: "rare-earths",
      name: "Rare Earths / Magnets",
      description: "Western REE mine-to-magnet and uranium/REE hybrid names",
    })
    .run();

  db.insert(themeTickers)
    .values([
      { themeId: "rare-earths", ticker: "USAR" },
      { themeId: "rare-earths", ticker: "MP" },
      { themeId: "rare-earths", ticker: "UUUU" },
    ])
    .run();

  const now = new Date().toISOString();
  const samples = [
    {
      id: "seed-mp-suozzi-2022",
      politicianId: "suozzi-thomas",
      ticker: "MP",
      side: "purchase",
      low: 15_001,
      high: 50_000,
      tradedOn: "2022-05-05",
      filedOn: "2022-05-20",
      raw: "Historical public disclosure (illustrative seed)",
    },
    {
      id: "seed-uuuu-jacobs-buy",
      politicianId: "jacobs-christopher",
      ticker: "UUUU",
      side: "purchase",
      low: 1_001,
      high: 15_000,
      tradedOn: "2022-04-11",
      filedOn: "2022-05-19",
      raw: null as string | null,
    },
    {
      id: "seed-uuuu-jacobs-sell",
      politicianId: "jacobs-christopher",
      ticker: "UUUU",
      side: "sale",
      low: 1_001,
      high: 15_000,
      tradedOn: "2022-06-16",
      filedOn: "2022-07-28",
      raw: null as string | null,
    },
    {
      id: "seed-usar-example",
      politicianId: "example-senator",
      ticker: "USAR",
      side: "purchase",
      low: 15_001,
      high: 50_000,
      tradedOn: "2026-06-02",
      filedOn: "2026-07-10",
      raw: "FICTIONAL seed row for Explorer UI — replace via real ingest",
    },
  ];

  db.insert(transactions)
    .values(
      samples.map((s) => ({
        id: s.id,
        politicianId: s.politicianId,
        ticker: s.ticker,
        side: s.side,
        amountRangeLow: s.low,
        amountRangeHigh: s.high,
        amountMidpoint: mid(s.low, s.high),
        tradedOn: s.tradedOn,
        filedOn: s.filedOn,
        lagDays: lagDays(s.tradedOn, s.filedOn),
        filingUrl: null,
        rawDescription: s.raw,
        source: "seed",
        createdAt: now,
      })),
    )
    .run();

  sqlite.close();
  console.log(`Seeded ${samples.length} sample transactions → ${dbPath}`);
  console.log(
    "Note: one USAR row is fictional for UI wiring; historical MP/UUUU rows mirror known public disclosures.",
  );
}

main();
