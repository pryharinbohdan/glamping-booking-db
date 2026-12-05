import type { ReactNode } from "react";
import type { SortOrder } from "../types/api";

export interface Column<T> {
  key: string;
  header: string;
  sortKey?: string;
  className?: string;
  render: (row: T) => ReactNode;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string | number;
  loading: boolean;
  emptyText: string;
  page: number;
  totalPages: number;
  total: number;
  sortBy: string;
  sortOrder: SortOrder;
  onSortChange: (sortKey: string) => void;
  onPageChange: (nextPage: number) => void;
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  loading,
  emptyText,
  page,
  totalPages,
  total,
  sortBy,
  sortOrder,
  onSortChange,
  onPageChange
}: DataTableProps<T>) {
  return (
    <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-stone-200 text-left text-sm">
          <thead className="bg-stone-50 text-xs font-semibold uppercase tracking-wide text-stone-600">
            <tr>
              {columns.map((col) => {
                const isSorted = col.sortKey && sortBy === col.sortKey;
                return (
                  <th key={col.key} className={`px-4 py-3 ${col.className ?? ""}`}>
                    {col.sortKey ? (
                      <button
                        type="button"
                        onClick={() => onSortChange(col.sortKey!)}
                        className="inline-flex items-center gap-1 font-semibold hover:text-emerald-800"
                      >
                        <span>{col.header}</span>
                        <span className="text-[10px]">
                          {isSorted ? (sortOrder === "asc" ? "▲" : "▼") : "⇅"}
                        </span>
                      </button>
                    ) : (
                      col.header
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-100 bg-white">
            {loading ? (
              <tr>
                <td colSpan={columns.length} className="px-4 py-8 text-center text-stone-400">
                  Завантаження даних...
                </td>
              </tr>
            ) : rows.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="px-4 py-8 text-center text-stone-500">
                  {emptyText}
                </td>
              </tr>
            ) : (
              rows.map((row) => (
                <tr key={rowKey(row)} className="hover:bg-stone-50/70">
                  {columns.map((col) => (
                    <td key={col.key} className={`px-4 py-3 align-top ${col.className ?? ""}`}>
                      {col.render(row)}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-stone-200 bg-stone-50 px-4 py-3 text-xs text-stone-600">
        <span>
          Усього записів: <b>{total}</b>
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={page <= 1 || loading}
            onClick={() => onPageChange(page - 1)}
            className="rounded-lg border border-stone-300 bg-white px-2.5 py-1 font-medium disabled:opacity-40"
          >
            Назад
          </button>
          <span>
            Сторінка {totalPages === 0 ? 0 : page} з {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages || loading}
            onClick={() => onPageChange(page + 1)}
            className="rounded-lg border border-stone-300 bg-white px-2.5 py-1 font-medium disabled:opacity-40"
          >
            Далі
          </button>
        </div>
      </div>
    </div>
  );
}
