import Link from "next/link";
import { ExplorerTable } from "@/components/ExplorerTable";
import { listExplorerRows } from "@/db/queries";

export const dynamic = "force-dynamic";

export default async function TickerPage({
  params,
}: {
  params: Promise<{ ticker: string }>;
}) {
  const { ticker: raw } = await params;
  const ticker = raw.toUpperCase();
  const rows = listExplorerRows({ ticker });

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>{ticker}</h1>
      <p style={{ color: "#a8b6c7" }}>
        Congress disclosures mentioning this ticker (seed / ingested).{" "}
        <Link href={`/explorer?ticker=${ticker}`} style={{ color: "#8ec7ff" }}>
          Explorer filter
        </Link>
      </p>
      <ExplorerTable rows={rows} />
    </div>
  );
}
