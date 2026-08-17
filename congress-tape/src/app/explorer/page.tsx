import { ExplorerTable } from "@/components/ExplorerTable";
import { listExplorerRows } from "@/db/queries";

export const dynamic = "force-dynamic";

export default async function ExplorerPage({
  searchParams,
}: {
  searchParams: Promise<{ theme?: string; ticker?: string; member?: string }>;
}) {
  const sp = await searchParams;
  let rows: ReturnType<typeof listExplorerRows> = [];
  let error: string | null = null;
  try {
    rows = listExplorerRows({
      themeId: sp.theme,
      ticker: sp.ticker,
      politicianId: sp.member,
    });
  } catch (e) {
    error = e instanceof Error ? e.message : "DB error — run npm run db:seed";
  }

  const filterBits = [
    sp.theme ? `theme=${sp.theme}` : null,
    sp.ticker ? `ticker=${sp.ticker}` : null,
    sp.member ? `member=${sp.member}` : null,
  ].filter(Boolean);

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Explorer</h1>
      <p style={{ color: "#a8b6c7" }}>
        Flexible blotter — sort any column, filter box, URL filters for theme /
        ticker / member. Crosstab pivot UI TBD.
        {filterBits.length ? (
          <>
            {" "}
            Active: <code>{filterBits.join(" · ")}</code>
          </>
        ) : null}
      </p>
      {error ? (
        <pre style={{ color: "#ffb4c0" }}>{error}</pre>
      ) : (
        <ExplorerTable rows={rows} />
      )}
    </div>
  );
}
