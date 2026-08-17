#!/usr/bin/env node
/**
 * Plain-JS seed so we don't need tsx IPC in restricted environments.
 * Mirrors scripts/seed.ts
 */
const Database = require("better-sqlite3");
const fs = require("node:fs");
const path = require("node:path");

function lagDays(tradedOn, filedOn) {
  const t = Date.parse(tradedOn);
  const f = Date.parse(filedOn);
  return Math.max(0, Math.round((f - t) / 86_400_000));
}

function mid(low, high) {
  return Math.round((low + high) / 2);
}

const dbPath = path.join(process.cwd(), "data", "congress-tape.db");
fs.mkdirSync(path.dirname(dbPath), { recursive: true });
if (fs.existsSync(dbPath)) fs.unlinkSync(dbPath);

const db = new Database(dbPath);
db.pragma("journal_mode = WAL");
db.pragma("foreign_keys = ON");

db.exec(`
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

const insertPolitician = db.prepare(
  `INSERT INTO politicians (id, full_name, chamber, party, state, active) VALUES (?, ?, ?, ?, ?, ?)`,
);
insertPolitician.run("suozzi-thomas", "Thomas R. Suozzi", "house", "D", "NY", 1);
insertPolitician.run("jacobs-christopher", "Christopher L. Jacobs", "house", "R", "NY", 0);
insertPolitician.run("example-senator", "Example Senator (seed)", "senate", "R", "TX", 1);

db.prepare(
  `INSERT INTO committees (id, name, chamber, jurisdiction_notes) VALUES (?, ?, ?, ?)`,
).run(
  "house-natural-resources",
  "House Natural Resources",
  "house",
  "Mining, public lands, critical minerals oversight",
);
db.prepare(
  `INSERT INTO committees (id, name, chamber, jurisdiction_notes) VALUES (?, ?, ?, ?)`,
).run(
  "senate-armed-services",
  "Senate Armed Services",
  "senate",
  "Defense industrial base, magnets / REE supply chain interest",
);

db.prepare(
  `INSERT INTO committee_members (politician_id, committee_id, role) VALUES (?, ?, ?)`,
).run("example-senator", "senate-armed-services", "member");
db.prepare(
  `INSERT INTO committee_members (politician_id, committee_id, role) VALUES (?, ?, ?)`,
).run("suozzi-thomas", "house-natural-resources", "member");

for (const a of [
  ["USAR", "USA Rare Earth"],
  ["MP", "MP Materials"],
  ["UUUU", "Energy Fuels"],
]) {
  db.prepare(
    `INSERT INTO assets (id, ticker, name, asset_type) VALUES (?, ?, ?, 'stock')`,
  ).run(a[0], a[0], a[1]);
}

db.prepare(`INSERT INTO themes (id, name, description) VALUES (?, ?, ?)`).run(
  "rare-earths",
  "Rare Earths / Magnets",
  "Western REE mine-to-magnet and uranium/REE hybrid names",
);

for (const t of ["USAR", "MP", "UUUU"]) {
  db.prepare(`INSERT INTO theme_tickers (theme_id, ticker) VALUES (?, ?)`).run(
    "rare-earths",
    t,
  );
}

const now = new Date().toISOString();
const insertTx = db.prepare(`
  INSERT INTO transactions (
    id, politician_id, ticker, side, amount_range_low, amount_range_high,
    amount_midpoint, traded_on, filed_on, lag_days, filing_url, raw_description, source, created_at
  ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, 'seed', ?)
`);

const samples = [
  ["seed-mp-suozzi-2022", "suozzi-thomas", "MP", "purchase", 15001, 50000, "2022-05-05", "2022-05-20", "Historical public disclosure (illustrative seed)"],
  ["seed-uuuu-jacobs-buy", "jacobs-christopher", "UUUU", "purchase", 1001, 15000, "2022-04-11", "2022-05-19", null],
  ["seed-uuuu-jacobs-sell", "jacobs-christopher", "UUUU", "sale", 1001, 15000, "2022-06-16", "2022-07-28", null],
  ["seed-usar-example", "example-senator", "USAR", "purchase", 15001, 50000, "2026-06-02", "2026-07-10", "FICTIONAL seed row for Explorer UI — replace via real ingest"],
];

for (const s of samples) {
  insertTx.run(
    s[0],
    s[1],
    s[2],
    s[3],
    s[4],
    s[5],
    mid(s[4], s[5]),
    s[6],
    s[7],
    lagDays(s[6], s[7]),
    s[8],
    now,
  );
}

db.close();
console.log(`Seeded ${samples.length} sample transactions → ${dbPath}`);
