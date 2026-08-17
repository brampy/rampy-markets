import Link from "next/link";

export const dynamic = "force-dynamic";

const SAMPLE_PACKS = [
  {
    id: "rare-earths-default",
    name: "Rare Earths default",
    blurb: "DoD / Commerce press + mining wire + IR for theme tickers.",
  },
  {
    id: "policy-only",
    name: "Policy only",
    blurb: "Gov and Congress.gov-style sources; no trade press.",
  },
  {
    id: "ir-only",
    name: "IR only",
    blurb: "Issuer press releases / IR RSS for watched tickers.",
  },
] as const;

const SAMPLE_SOURCES = [
  { id: "dod-press", name: "DoD press", type: "gov" },
  { id: "commerce-press", name: "Commerce press", type: "gov" },
  { id: "usar-ir", name: "USAR IR", type: "rss" },
  { id: "mp-ir", name: "MP Materials IR", type: "rss" },
] as const;

export default function NewsPage() {
  return (
    <div>
      <h1 style={{ marginTop: 0 }}>News</h1>
      <p style={{ color: "#a8b6c7", maxWidth: 720 }}>
        Separate aggregator from the disclosure blotter. Feed is{" "}
        <strong>tailored to sources you enable</strong> — packs per theme,
        ticker, or personal preference. Prefer RSS / official wires. Spec:{" "}
        <code>docs/NEWS.md</code>.
      </p>

      <h2 style={{ fontSize: "1.05rem", marginTop: "1.5rem" }}>Source packs</h2>
      <div
        style={{
          display: "grid",
          gap: "0.75rem",
          gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))",
        }}
      >
        {SAMPLE_PACKS.map((p) => (
          <div
            key={p.id}
            style={{
              border: "1px solid #243041",
              borderRadius: 8,
              padding: "1rem",
              background: "#15202b",
            }}
          >
            <div style={{ fontWeight: 600 }}>{p.name}</div>
            <div style={{ color: "#8b98a8", fontSize: "0.85rem", marginTop: 6 }}>
              {p.blurb}
            </div>
          </div>
        ))}
      </div>

      <h2 style={{ fontSize: "1.05rem", marginTop: "1.75rem" }}>
        Example allowlist
      </h2>
      <ul style={{ color: "#a8b6c7", lineHeight: 1.6 }}>
        {SAMPLE_SOURCES.map((s) => (
          <li key={s.id}>
            <code>{s.id}</code> — {s.name}{" "}
            <span style={{ color: "#8b98a8" }}>({s.type})</span>
          </li>
        ))}
      </ul>

      <p style={{ color: "#8b98a8", marginTop: "1.5rem" }}>
        Ingest + filters stub. Theme strip:{" "}
        <Link href="/themes/rare-earths" style={{ color: "#8ec7ff" }}>
          Rare Earths
        </Link>
        .
      </p>
    </div>
  );
}
