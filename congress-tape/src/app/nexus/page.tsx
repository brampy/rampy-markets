import Link from "next/link";

export const dynamic = "force-dynamic";

const TYPES = [
  {
    id: "committee_jurisdiction",
    title: "Committee ↔ ticker",
    blurb: "Member sits on a committee whose jurisdiction covers the name/theme.",
  },
  {
    id: "cluster_peers",
    title: "Congress peer cluster",
    blurb: "Multiple members trade the same ticker within a short window.",
  },
  {
    id: "cluster_corporate",
    title: "Corporate Form 4 cluster",
    blurb: "Multiple officers/directors file Form 4s in the same name/window.",
  },
  {
    id: "congress_corporate_coincident",
    title: "Congress ↔ corporate",
    blurb: "STOCK Act PTR and Form 4 land on the same ticker in a tight window.",
  },
  {
    id: "bill_proximity",
    title: "Bill proximity",
    blurb: "Trade near intro / markup / vote on a tagged bill.",
  },
  {
    id: "agency_action",
    title: "Agency action",
    blurb: "Trade near DoD / Commerce / DOE actions affecting the issuer.",
  },
  {
    id: "corporate_event",
    title: "Corporate event",
    blurb: "Trade near M&A, funding, earnings, or major project news.",
  },
  {
    id: "late_filing",
    title: "Late filing × other",
    blurb: "High disclosure lag combined with another nexus (review priority).",
  },
] as const;

export default function NexusPage() {
  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Nexus feed</h1>
      <p style={{ color: "#a8b6c7", maxWidth: 720 }}>
        Planned surface for <strong>possible links</strong> between STOCK Act
        disclosures, <strong>SEC Form 4</strong> insider filings, committees,
        bills, and curated events. Technical flags (52w, breakouts, RVOL,
        lag-moved) attach on the trade row — see{" "}
        <code>docs/TECHNICAL_FLAGS.md</code>. Automated associations for
        research — not proof of illegal insider trading. See{" "}
        <code>docs/NEXUS.md</code>.
      </p>
      <div
        style={{
          display: "grid",
          gap: "0.75rem",
          gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))",
          marginTop: "1.25rem",
        }}
      >
        {TYPES.map((t) => (
          <div
            key={t.id}
            style={{
              border: "1px solid #243041",
              borderRadius: 8,
              padding: "1rem",
              background: "#15202b",
            }}
          >
            <div style={{ fontWeight: 600 }}>{t.title}</div>
            <div style={{ color: "#8b98a8", fontSize: "0.85rem", marginTop: 6 }}>
              {t.blurb}
            </div>
            <div style={{ color: "#5c6b7a", fontSize: "0.75rem", marginTop: 10 }}>
              detector: {t.id} · not wired yet
            </div>
          </div>
        ))}
      </div>
      <p style={{ marginTop: "1.5rem" }}>
        <Link href="/themes/rare-earths" style={{ color: "#8ec7ff" }}>
          Rare Earths theme
        </Link>
        {" · "}
        <Link href="/explorer" style={{ color: "#8ec7ff" }}>
          Explorer
        </Link>
      </p>
    </div>
  );
}
