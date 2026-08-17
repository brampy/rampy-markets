import Link from "next/link";
import { listThemes } from "@/db/queries";

export const dynamic = "force-dynamic";

export default function HomePage() {
  let themes: Awaited<ReturnType<typeof listThemes>> = [];
  let error: string | null = null;
  try {
    themes = listThemes();
  } catch (e) {
    error =
      e instanceof Error
        ? e.message
        : "Database missing — run npm run db:seed from congress-tape/";
  }

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Theme dashboards</h1>
      <p style={{ color: "#a8b6c7", maxWidth: 640 }}>
        Intranet Congress tape scaffold. Start from a theme, or open the full{" "}
        <Link href="/explorer" style={{ color: "#8ec7ff" }}>
          Explorer
        </Link>{" "}
        for sortable columns and filters. Crosstabs come next.
      </p>
      {error ? (
        <pre
          style={{
            background: "#2a1520",
            color: "#ffb4c0",
            padding: "1rem",
            borderRadius: 8,
            whiteSpace: "pre-wrap",
          }}
        >
          {error}
        </pre>
      ) : (
        <ul style={{ listStyle: "none", padding: 0, display: "grid", gap: "0.75rem" }}>
          {themes.map((t) => (
            <li key={t.id}>
              <Link
                href={`/themes/${t.id}`}
                style={{
                  display: "block",
                  padding: "1rem 1.1rem",
                  border: "1px solid #243041",
                  borderRadius: 8,
                  background: "#15202b",
                  color: "#e7ecf1",
                  textDecoration: "none",
                }}
              >
                <strong>{t.name}</strong>
                <div style={{ color: "#8b98a8", fontSize: "0.9rem", marginTop: 4 }}>
                  {t.description}
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
