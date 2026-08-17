import Link from "next/link";

export const dynamic = "force-dynamic";

/** Committee pages — roster + filtered Explorer come after ingest maps memberships. */
export default async function CommitteePage({
  params,
}: {
  params: Promise<{ committeeId: string }>;
}) {
  const { committeeId } = await params;
  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Committee: {committeeId}</h1>
      <p style={{ color: "#a8b6c7" }}>
        Stub route. Next: load committee roster, jurisdiction notes, and
        Explorer filter for members on this committee.
      </p>
      <p>
        <Link href="/explorer" style={{ color: "#8ec7ff" }}>
          Explorer
        </Link>
      </p>
    </div>
  );
}
