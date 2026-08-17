"use client";

import {
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
} from "@tanstack/react-table";
import Link from "next/link";
import { useMemo, useState, type CSSProperties } from "react";
import type { ExplorerRow } from "@/db/queries";

function formatBand(low: number, high: number): string {
  const fmt = (n: number) =>
    n >= 1000 ? `$${(n / 1000).toFixed(n % 1000 === 0 ? 0 : 1)}k` : `$${n}`;
  return `${fmt(low)}–${fmt(high)}`;
}

const th: CSSProperties = {
  textAlign: "left",
  padding: "0.5rem 0.6rem",
  borderBottom: "1px solid #2a3a4d",
  cursor: "pointer",
  whiteSpace: "nowrap",
  fontSize: "0.8rem",
  color: "#a8b6c7",
  userSelect: "none",
};

const td: CSSProperties = {
  padding: "0.45rem 0.6rem",
  borderBottom: "1px solid #1c2836",
  fontSize: "0.85rem",
  whiteSpace: "nowrap",
};

export function ExplorerTable({ rows }: { rows: ExplorerRow[] }) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: "tradedOn", desc: true },
  ]);
  const [globalFilter, setGlobalFilter] = useState("");

  const columns = useMemo<ColumnDef<ExplorerRow>[]>(
    () => [
      {
        accessorKey: "tradedOn",
        header: "Traded",
      },
      {
        accessorKey: "filedOn",
        header: "Filed",
      },
      {
        accessorKey: "lagDays",
        header: "Lag",
      },
      {
        accessorKey: "ticker",
        header: "Ticker",
        cell: ({ getValue }) => {
          const t = String(getValue());
          return (
            <Link href={`/ticker/${t}`} style={{ color: "#8ec7ff" }}>
              {t}
            </Link>
          );
        },
      },
      {
        accessorKey: "side",
        header: "Side",
      },
      {
        id: "band",
        accessorFn: (r) => r.amountMidpoint,
        header: "Amount (est. mid)",
        cell: ({ row }) =>
          formatBand(row.original.amountRangeLow, row.original.amountRangeHigh),
      },
      {
        accessorKey: "politicianName",
        header: "Member",
        cell: ({ row }) => (
          <Link
            href={`/member/${row.original.politicianId}`}
            style={{ color: "#8ec7ff" }}
          >
            {row.original.politicianName}
          </Link>
        ),
      },
      {
        accessorKey: "party",
        header: "Party",
      },
      {
        accessorKey: "chamber",
        header: "Chamber",
      },
      {
        accessorKey: "source",
        header: "Source",
      },
    ],
    [],
  );

  const table = useReactTable({
    data: rows,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  return (
    <div>
      <div style={{ marginBottom: "0.75rem", display: "flex", gap: "0.75rem" }}>
        <input
          value={globalFilter}
          onChange={(e) => setGlobalFilter(e.target.value)}
          placeholder="Filter ticker, member, side…"
          style={{
            flex: 1,
            maxWidth: 420,
            padding: "0.5rem 0.65rem",
            borderRadius: 6,
            border: "1px solid #2a3a4d",
            background: "#0b1016",
            color: "#e7ecf1",
          }}
        />
        <span style={{ color: "#8b98a8", fontSize: "0.85rem", alignSelf: "center" }}>
          {table.getRowModel().rows.length} rows · click headers to sort
        </span>
      </div>
      <div style={{ overflowX: "auto", border: "1px solid #243041", borderRadius: 8 }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id} style={{ background: "#15202b" }}>
                {hg.headers.map((header) => (
                  <th
                    key={header.id}
                    style={th}
                    onClick={header.column.getToggleSortingHandler()}
                  >
                    {flexRender(header.column.columnDef.header, header.getContext())}
                    {{
                      asc: " ↑",
                      desc: " ↓",
                    }[header.column.getIsSorted() as string] ?? null}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} style={td}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
