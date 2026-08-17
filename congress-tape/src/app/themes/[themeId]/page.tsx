import Link from "next/link";
import { ExplorerTable } from "@/components/ExplorerTable";
import { getThemeTickers, listExplorerRows, listThemes } from "@/db/queries";

export const dynamic = "force-dynamic";

export default async function ThemePage({
  params,
}: {
  params: Promise<{ themeId: string }>;
}) {
  const { themeId } = await params;
  const themes = listThemes();
  const theme = themes.find((t) => t.id === themeId);
  const tickers = theme ? getThemeTickers(themeId) : [];
  const rows = theme ? listExplorerRows({ themeId }) : [];

  if (!theme) {
    return (
      <div>
        <h1>Theme not found</h1>
        <Link href="/">Back</Link>
      </div>
    );
  }

  const buys = rows.filter((r) => r.side === "purchase").length;
  const sells = rows.filter((r) => r.side === "sale").length;

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>{theme.name}</h1>
      <p style={{ color: "#a8b6c7" }}>{theme.description}</p>
      <div
        style={{
          display: "flex",
          gap: "1rem",
          flexWrap: "wrap",
          marginBottom: "1rem",
        }}
      >
        <Stat label="Tickers" value={String(tickers.length)} />
        <Stat label="Trades (seed)" value={String(rows.length)} />
        <Stat label="Purchases" value={String(buys)} />
        <Stat label="Sales" value={String(sells)} />
      </div>
      <p style={{ fontSize: "0.9rem" }}>
        Universe:{" "}
        {tickers.map((t, i) => (
          <span key={t}>
            {i > 0 ? " · " : null}
            <Link href={`/ticker/${t}`} style={{ color: "#8ec7ff" }}>
              {t}
            </Link>
          </span>
        ))}
      </p>
      <p>
        <Link
          href={`/explorer?theme=${themeId}`}
          style={{ color: "#8ec7ff" }}
        >
          Open in Explorer →
        </Link>
      </p>
      <ExplorerTable rows={rows} />
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div
      style={{
        padding: "0.75rem 1rem",
        border: "1px solid #243041",
        borderRadius: 8,
        background: "#15202b",
        minWidth: 100,
      }}
    >
      <div style={{ color: "#8b98a8", fontSize: "0.75rem" }}>{label}</div>
      <div style={{ fontSize: "1.25rem", fontWeight: 600 }}>{value}</div>
    </div>
  );
}
