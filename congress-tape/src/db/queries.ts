import { asc, desc, eq, inArray } from "drizzle-orm";
import { getDb } from "./client";
import {
  politicians,
  themeTickers,
  themes,
  transactions,
} from "./schema";

export type ExplorerRow = {
  id: string;
  tradedOn: string;
  filedOn: string;
  lagDays: number;
  ticker: string;
  side: string;
  amountRangeLow: number;
  amountRangeHigh: number;
  amountMidpoint: number;
  politicianId: string;
  politicianName: string;
  party: string;
  chamber: string;
  state: string;
  filingUrl: string | null;
  source: string;
  rawDescription: string | null;
};

export function listThemes() {
  const db = getDb();
  return db.select().from(themes).all();
}

export function getThemeTickers(themeId: string): string[] {
  const db = getDb();
  return db
    .select({ ticker: themeTickers.ticker })
    .from(themeTickers)
    .where(eq(themeTickers.themeId, themeId))
    .all()
    .map((r) => r.ticker);
}

export function listExplorerRows(opts?: {
  themeId?: string;
  ticker?: string;
  politicianId?: string;
}): ExplorerRow[] {
  const db = getDb();
  const rows = db
    .select({
      id: transactions.id,
      tradedOn: transactions.tradedOn,
      filedOn: transactions.filedOn,
      lagDays: transactions.lagDays,
      ticker: transactions.ticker,
      side: transactions.side,
      amountRangeLow: transactions.amountRangeLow,
      amountRangeHigh: transactions.amountRangeHigh,
      amountMidpoint: transactions.amountMidpoint,
      politicianId: transactions.politicianId,
      politicianName: politicians.fullName,
      party: politicians.party,
      chamber: politicians.chamber,
      state: politicians.state,
      filingUrl: transactions.filingUrl,
      source: transactions.source,
      rawDescription: transactions.rawDescription,
    })
    .from(transactions)
    .innerJoin(politicians, eq(transactions.politicianId, politicians.id))
    .orderBy(desc(transactions.tradedOn), asc(transactions.ticker))
    .all();

  let filtered = rows;
  if (opts?.ticker) {
    const t = opts.ticker.toUpperCase();
    filtered = filtered.filter((r) => r.ticker === t);
  }
  if (opts?.politicianId) {
    filtered = filtered.filter((r) => r.politicianId === opts.politicianId);
  }
  if (opts?.themeId) {
    const tickers = new Set(getThemeTickers(opts.themeId));
    filtered = filtered.filter((r) => tickers.has(r.ticker));
  }
  return filtered;
}

export function listTickersInDb(): string[] {
  const db = getDb();
  const rows = db
    .selectDistinct({ ticker: transactions.ticker })
    .from(transactions)
    .orderBy(asc(transactions.ticker))
    .all();
  return rows.map((r) => r.ticker);
}

export function getPolitician(id: string) {
  const db = getDb();
  return (
    db.select().from(politicians).where(eq(politicians.id, id)).get() ?? null
  );
}

export function themeTickerSet(themeId: string) {
  return inArray(transactions.ticker, getThemeTickers(themeId));
}
