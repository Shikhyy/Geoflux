"use client";

import { useMemo, useState, type ReactNode } from "react";
import { ArrowDown, ArrowUp, ChevronsUpDown } from "lucide-react";

export type DataColumn<T> = { key: string; label: string; value: (row: T) => string | number | null | undefined; render?: (row: T) => ReactNode; numeric?: boolean };

export function TerminalDataTable<T>({ rows, columns, rowKey, selected, onSelect }: {
  rows: T[]; columns: DataColumn<T>[]; rowKey: (row: T) => string; selected?: string; onSelect?: (row: T) => void;
}) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: string; direction: 1 | -1 } | null>(null);
  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = rows.filter(row => !needle || columns.some(column => String(column.value(row) ?? "").toLowerCase().includes(needle)));
    const column = columns.find(item => item.key === sort?.key);
    if (!column || !sort) return filtered;
    return [...filtered].sort((a, b) => {
      const left = column.value(a), right = column.value(b);
      if (left == null) return right == null ? 0 : 1;
      if (right == null) return -1;
      const comparison = typeof left === "number" && typeof right === "number" ? left - right : String(left).localeCompare(String(right));
      return comparison * sort.direction;
    });
  }, [rows, columns, query, sort]);
  return <div className="terminal-data-table">
    <div className="table-tools"><label>Filter rows <input value={query} onChange={event => setQuery(event.target.value)} placeholder="Type to filter" /></label><span>{visible.length} / {rows.length} rows</span></div>
    <div className="table-scroll"><table className="terminal-table"><thead><tr>{columns.map(column => {
      const active = sort?.key === column.key;
      const Icon = active ? sort.direction === 1 ? ArrowUp : ArrowDown : ChevronsUpDown;
      return <th key={column.key} className={column.numeric ? "numeric" : ""} aria-sort={active ? sort.direction === 1 ? "ascending" : "descending" : "none"}>
        <button onClick={() => setSort({ key: column.key, direction: active && sort.direction === 1 ? -1 : 1 })}>{column.label}<Icon size={12}/></button>
      </th>;
    })}</tr></thead><tbody>{visible.map(row => <tr key={rowKey(row)} className={selected === rowKey(row) ? "selected-row" : ""}>
      {columns.map((column, index) => <td key={column.key} className={column.numeric ? "numeric" : ""}>
        {index === 0 && onSelect ? <button className="table-row-select" onClick={() => onSelect(row)}>{column.render ? column.render(row) : column.value(row) ?? "—"}</button> : column.render ? column.render(row) : column.value(row) ?? "—"}
      </td>)}
    </tr>)}</tbody></table>{!visible.length && <p className="detail-text">No matching rows.</p>}</div>
  </div>;
}
