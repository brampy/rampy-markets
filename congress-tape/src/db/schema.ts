import { integer, primaryKey, sqliteTable, text } from "drizzle-orm/sqlite-core";

export const politicians = sqliteTable("politicians", {
  id: text("id").primaryKey(),
  bioguideId: text("bioguide_id"),
  fullName: text("full_name").notNull(),
  chamber: text("chamber").notNull(), // house | senate
  party: text("party").notNull(),
  state: text("state").notNull(),
  active: integer("active").notNull().default(1),
});

export const committees = sqliteTable("committees", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  chamber: text("chamber").notNull(),
  jurisdictionNotes: text("jurisdiction_notes"),
});

export const committeeMembers = sqliteTable(
  "committee_members",
  {
    politicianId: text("politician_id")
      .notNull()
      .references(() => politicians.id),
    committeeId: text("committee_id")
      .notNull()
      .references(() => committees.id),
    role: text("role"),
  },
  (t) => [primaryKey({ columns: [t.politicianId, t.committeeId] })],
);

export const assets = sqliteTable("assets", {
  id: text("id").primaryKey(),
  ticker: text("ticker").notNull(),
  name: text("name").notNull(),
  assetType: text("asset_type").notNull().default("stock"),
});

export const themes = sqliteTable("themes", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  description: text("description"),
});

export const themeTickers = sqliteTable(
  "theme_tickers",
  {
    themeId: text("theme_id")
      .notNull()
      .references(() => themes.id),
    ticker: text("ticker").notNull(),
  },
  (t) => [primaryKey({ columns: [t.themeId, t.ticker] })],
);

export const transactions = sqliteTable("transactions", {
  id: text("id").primaryKey(),
  politicianId: text("politician_id")
    .notNull()
    .references(() => politicians.id),
  ticker: text("ticker").notNull(),
  side: text("side").notNull(), // purchase | sale | exchange | unknown
  amountRangeLow: integer("amount_range_low").notNull(),
  amountRangeHigh: integer("amount_range_high").notNull(),
  amountMidpoint: integer("amount_midpoint").notNull(),
  tradedOn: text("traded_on").notNull(),
  filedOn: text("filed_on").notNull(),
  lagDays: integer("lag_days").notNull(),
  filingUrl: text("filing_url"),
  rawDescription: text("raw_description"),
  source: text("source").notNull().default("seed"),
  createdAt: text("created_at").notNull(),
});
