import Link from "next/link";
import { ExplorerTable } from "@/components/ExplorerTable";
import { getPolitician, listExplorerRows } from "@/db/queries";

export const dynamic = "force-dynamic";

export default async function MemberPage({
  params,
}: {
  params: Promise<{ memberId: string }>;
}) {
  const { memberId } = await params;
  const politician = getPolitician(memberId);
  const rows = listExplorerRows({ politicianId: memberId });

  if (!politician) {
    return (
      <div>
        <h1>Member not found</h1>
        <Link href="/explorer">Explorer</Link>
      </div>
    );
  }

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>{politician.fullName}</h1>
      <p style={{ color: "#a8b6c7" }}>
        {politician.chamber} · {politician.party}-{politician.state}
        {" · "}
        <Link
          href={`/explorer?member=${memberId}`}
          style={{ color: "#8ec7ff" }}
        >
          Explorer filter
        </Link>
      </p>
      <ExplorerTable rows={rows} />
    </div>
  );
}
