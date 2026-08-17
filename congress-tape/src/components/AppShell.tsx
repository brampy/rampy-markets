import type { CSSProperties, ReactNode } from "react";
import Link from "next/link";

const shell: CSSProperties = {
  minHeight: "100vh",
  background: "#0f1419",
  color: "#e7ecf1",
  fontFamily: "ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif",
};

const nav: CSSProperties = {
  display: "flex",
  gap: "1rem",
  flexWrap: "wrap",
  alignItems: "center",
  padding: "0.85rem 1.25rem",
  borderBottom: "1px solid #243041",
  background: "#121a22",
};

const link: CSSProperties = {
  color: "#8ec7ff",
  textDecoration: "none",
  fontSize: "0.95rem",
};

const main: CSSProperties = {
  padding: "1.25rem",
  maxWidth: "1200px",
  margin: "0 auto",
};

const footer: CSSProperties = {
  marginTop: "2rem",
  padding: "1rem 1.25rem",
  borderTop: "1px solid #243041",
  color: "#8b98a8",
  fontSize: "0.8rem",
  lineHeight: 1.45,
};

export function AppShell({
  title,
  children,
}: {
  title?: string;
  children: ReactNode;
}) {
  return (
    <div style={shell}>
      <nav style={nav}>
        <strong style={{ marginRight: "0.5rem" }}>Congress Tape</strong>
        <Link href="/" style={link}>
          Themes
        </Link>
        <Link href="/explorer" style={link}>
          Explorer
        </Link>
        <Link href="/nexus" style={link}>
          Nexuses
        </Link>
        <Link href="/news" style={link}>
          News
        </Link>
        <Link href="/themes/rare-earths" style={link}>
          Rare Earths
        </Link>
        {title ? (
          <span style={{ marginLeft: "auto", color: "#8b98a8", fontSize: "0.9rem" }}>
            {title}
          </span>
        ) : null}
      </nav>
      <main style={main}>{children}</main>
      <footer style={footer}>
        Public STOCK Act disclosures. Amounts are ranges. Filings may lag ~45 days.
        Not investment advice. Disclosures ≠ illegal insider trading. Verify via filing
        links. Intranet / personal use.
      </footer>
    </div>
  );
}
