/**
 * STOCK Act PTR ingest stub.
 *
 * Production: pull House Clerk + Senate eFD disclosures, normalize into `transactions`.
 * Do not scrape Quiver / Unusual Whales as the primary source.
 *
 * Usage: npm run ingest
 */

type IngestStats = {
  fetched: number;
  inserted: number;
  skipped: number;
};

export async function ingestFromOfficialSources(): Promise<IngestStats> {
  // TODO:
  // 1. Fetch House PTR index / XML
  // 2. Fetch Senate eFD PTR exports
  // 3. Parse ticker, side, amount bands, dates, member identity
  // 4. Upsert politicians + transactions with filing_url
  console.warn(
    "[ingest] Stub only — wire House Clerk + Senate eFD next. No network fetch performed.",
  );
  return { fetched: 0, inserted: 0, skipped: 0 };
}

async function main() {
  const stats = await ingestFromOfficialSources();
  console.log(JSON.stringify(stats, null, 2));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
