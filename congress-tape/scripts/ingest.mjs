#!/usr/bin/env node
/**
 * STOCK Act PTR ingest stub.
 * Production: House Clerk + Senate eFD → transactions table.
 */
console.warn(
  "[ingest] Stub only — wire House Clerk + Senate eFD next. No network fetch performed.",
);
console.log(JSON.stringify({ fetched: 0, inserted: 0, skipped: 0 }, null, 2));
