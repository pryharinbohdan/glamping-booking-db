import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  managerCancelBooking,
  managerListAuditLogs,
  managerListBookings,
  managerReportSummary,
  type BookingAuditLogItem,
  type ManagerBookingItem,
  type ManagerReportSummary
} from "../../api/manager";
import { Alert } from "../../components/Alert";
import { DataTable, type Column } from "../../components/DataTable";
import { HoldCountdown } from "../../components/HoldCountdown";
import { StatusBadge } from "../../components/StatusBadge";
import type { BookingStatus, SortOrder } from "../../types/api";

type OperationsTab = "bookings" | "audit";

function formatKyivDateTime(iso: string): string {
  return new Date(iso).toLocaleString("uk-UA", {
    timeZone: "Europe/Kyiv",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit"
  });
}

export function ManagerBookingsPage() {
  const [activeTab, setActiveTab] = useState<OperationsTab>("bookings");

  // Зведений звіт за періодом
  const [reportDateFrom, setReportDateFrom] = useState("");
  const [reportDateTo, setReportDateTo] = useState("");
  const [summary, setSummary] = useState<ManagerReportSummary | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(true);

  // Фільтри бронювань
  const [bStatus, setBStatus] = useState<BookingStatus | "">("");
  const [bUnitId, setBUnitId] = useState("");
  const [bUserId, setBUserId] = useState("");
  const [bDateFrom, setBDateFrom] = useState("");
  const [bDateTo, setBDateTo] = useState("");

  // Фільтри аудиту
  const [aBookingId, setABookingId] = useState("");
  const [aNewStatus, setANewStatus] = useState<BookingStatus | "">("");

  // Стан таблиць
  const [bookings, setBookings] = useState<ManagerBookingItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<BookingAuditLogItem[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState<SortOrder>("desc");
  const [tableLoading, setTableLoading] = useState(true);

  const [busyBookingId, setBusyBookingId] = useState<number | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const loadSummary = useCallback(async (from?: string, to?: string) => {
    setSummaryLoading(true);
    try {
      const res = await managerReportSummary({
        date_from: from || undefined,
        date_to: to || undefined
      });
      setSummary(res);
    } catch (err) {
      setError(err);
    } finally {
      setSummaryLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSummary();
  }, [loadSummary]);

  const loadTable = useCallback(
    async (targetPage: number) => {
      setTableLoading(true);
      setError(null);
      try {
        if (activeTab === "bookings") {
          const res = await managerListBookings({
            status: bStatus,
            unit_id: bUnitId ? Number(bUnitId) : undefined,
            user_id: bUserId ? Number(bUserId) : undefined,
            date_from: bDateFrom || undefined,
            date_to: bDateTo || undefined,
            page: targetPage,
            page_size: 10,
            sort_by: sortBy,
            sort_order: sortOrder
          });
          setBookings(res.items);
          setPage(res.page);
          setTotal(res.total);
          setTotalPages(res.total_pages);
        } else {
          const res = await managerListAuditLogs({
            booking_id: aBookingId ? Number(aBookingId) : undefined,
            new_status: aNewStatus,
            page: targetPage,
            page_size: 15,
            sort_by: sortBy,
            sort_order: sortOrder
          });
          setAuditLogs(res.items);
          setPage(res.page);
          setTotal(res.total);
          setTotalPages(res.total_pages);
        }
      } catch (err) {
        setError(err);
      } finally {
        setTableLoading(false);
      }
    },
    [activeTab, bStatus, bUnitId, bUserId, bDateFrom, bDateTo, aBookingId, aNewStatus, sortBy, sortOrder]
  );

  useEffect(() => {
    void loadTable(1);
  }, [loadTable]);

  const handleReportSubmit = (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    void loadSummary(reportDateFrom, reportDateTo);
  };

  const handleSwitchTab = (next: OperationsTab) => {
    setActiveTab(next);
    setSortBy("created_at");
    setSortOrder("desc");
    setPage(1);
    setInfoMsg(null);
  };

  const handleSort = (key: string) => {
    if (sortBy === key) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(key);
      setSortOrder("desc");
    }
  };

  const handleManagerCancel = async (bookingId: number) => {
    const reason = window.prompt(
      `Причина скасування бронювання #${bookingId} (необовʼязково):`,
      "Скасовано менеджером"
    );
    if (reason === null) {
      return;
    }
    setBusyBookingId(bookingId);
    setError(null);
    setInfoMsg(null);
    try {
      await managerCancelBooking(bookingId, reason.trim() || undefined);
      setInfoMsg(`Бронювання #${bookingId} скасовано; запис додано до журналу аудиту.`);
      await Promise.all([loadTable(page), loadSummary(reportDateFrom, reportDateTo)]);
    } catch (err) {
      setError(err);
    } finally {
      setBusyBookingId(null);
    }
  };

  const bookingColumns: Column<ManagerBookingItem>[] = [
    {
      key: "id",
      header: "ID",
      sortKey: "id",
      render: (b) => <span className="font-mono">#{b.id}</span>
    },
    {
      key: "unit",
      header: "Юніт / Локація",
      render: (b) => (
        <div>
          <p className="font-semibold text-stone-900">{b.unit.name}</p>
          <p className="text-xs text-stone-500">
            {b.unit.location.name} (unit_id={b.unit_id})
          </p>
        </div>
      )
    },
    {
      key: "user",
      header: "Клієнт",
      render: (b) => (
        <div>
          <p className="font-medium text-stone-900">{b.user.full_name}</p>
          <p className="text-xs text-stone-500">{b.user.email}</p>
          {b.user.phone && <p className="text-xs text-stone-400">{b.user.phone}</p>}
        </div>
      )
    },
    {
      key: "dates",
      header: "Період",
      sortKey: "check_in_date",
      render: (b) => (
        <div>
          <p className="font-medium">
            {b.check_in_date} → {b.check_out_date}
          </p>
          <p className="text-xs text-stone-500">{b.nights} ночей</p>
        </div>
      )
    },
    {
      key: "amount",
      header: "Сума",
      sortKey: "total_amount",
      render: (b) => <span className="font-semibold">{b.total_amount} ₴</span>
    },
    {
      key: "status",
      header: "Статус",
      sortKey: "status",
      render: (b) => (
        <div className="space-y-1">
          <StatusBadge status={b.status} />
          {b.status === "hold" && b.remaining_seconds > 0 && (
            <div>
              <HoldCountdown remainingSeconds={b.remaining_seconds} />
            </div>
          )}
        </div>
      )
    },
    {
      key: "actions",
      header: "Дії",
      render: (b) =>
        b.status === "hold" || b.status === "confirmed" ? (
          <button
            type="button"
            disabled={busyBookingId === b.id}
            onClick={() => void handleManagerCancel(b.id)}
            className="rounded-lg border border-rose-300 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-50"
          >
            {busyBookingId === b.id ? "..." : "Скасувати"}
          </button>
        ) : (
          <span className="text-xs text-stone-400">—</span>
        )
    }
  ];

  const auditColumns: Column<BookingAuditLogItem>[] = [
    { key: "id", header: "ID", sortKey: "id", render: (a) => <span className="font-mono">#{a.id}</span> },
    {
      key: "booking_id",
      header: "Бронь",
      render: (a) => <span className="font-mono font-semibold">#{a.booking_id}</span>
    },
    {
      key: "transition",
      header: "Перехід статусу",
      sortKey: "new_status",
      render: (a) => (
        <div className="flex flex-wrap items-center gap-1.5">
          {a.old_status ? (
            <StatusBadge status={a.old_status} />
          ) : (
            <span className="rounded bg-stone-100 px-2 py-0.5 font-mono text-xs text-stone-500">
              null
            </span>
          )}
          <span className="text-stone-400">→</span>
          <StatusBadge status={a.new_status} />
        </div>
      )
    },
    {
      key: "actor",
      header: "Хто змінив",
      render: (a) =>
        a.changed_by_email ? (
          <span className="text-stone-800">{a.changed_by_email}</span>
        ) : (
          <span className="rounded bg-stone-100 px-2 py-0.5 text-xs text-stone-600">
            Система (auto-expire)
          </span>
        )
    },
    {
      key: "reason",
      header: "Причина",
      render: (a) => <span className="text-xs text-stone-600">{a.reason ?? "—"}</span>
    },
    {
      key: "created_at",
      header: "Час (Kyiv)",
      sortKey: "created_at",
      render: (a) => (
        <span className="whitespace-nowrap font-mono text-xs text-stone-500">
          {formatKyivDateTime(a.created_at)}
        </span>
      )
    }
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-stone-900">Бронювання, аудит і звіти (Менеджер)</h1>
        <p className="mt-1 text-sm text-stone-500">
          Зведені показники за період, керування всіма бронюваннями та незмінний журнал аудиту.
        </p>
      </div>

      {/* Зведений звіт */}
      <section className="rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-end justify-between gap-4 border-b border-stone-100 pb-4">
          <div>
            <h2 className="text-base font-bold text-stone-900">Зведений звіт (Summary)</h2>
            <p className="text-xs text-stone-500">
              Агрегація на рівні PostgreSQL за датою заїзду (або за весь час).
            </p>
          </div>
          <form onSubmit={handleReportSubmit} className="flex flex-wrap items-end gap-2">
            <div>
              <label className="mb-1 block text-xs text-stone-500">З дати</label>
              <input
                type="date"
                value={reportDateFrom}
                onChange={(e) => setReportDateFrom(e.target.value)}
                className="rounded-lg border border-stone-300 px-2.5 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-stone-500">По дату</label>
              <input
                type="date"
                value={reportDateTo}
                onChange={(e) => setReportDateTo(e.target.value)}
                className="rounded-lg border border-stone-300 px-2.5 py-1.5 text-xs"
              />
            </div>
            <button
              type="submit"
              disabled={summaryLoading}
              className="rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
            >
              Застосувати
            </button>
            <button
              type="button"
              onClick={() => {
                setReportDateFrom("");
                setReportDateTo("");
                void loadSummary("", "");
              }}
              className="rounded-lg border border-stone-300 px-3 py-1.5 text-xs font-medium text-stone-600 hover:bg-stone-100"
            >
              За весь час
            </button>
          </form>
        </div>

        {summary && (
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <div className="rounded-xl bg-stone-50 p-3">
              <p className="text-xs text-stone-500">Усього броней</p>
              <p className="mt-1 text-xl font-bold text-stone-900">{summary.total_bookings}</p>
            </div>
            <div className="rounded-xl bg-emerald-50 p-3">
              <p className="text-xs text-emerald-700">Підтверджено</p>
              <p className="mt-1 text-xl font-bold text-emerald-900">{summary.confirmed_count}</p>
              <p className="text-xs font-medium text-emerald-700">
                {summary.total_confirmed_revenue} ₴
              </p>
            </div>
            <div className="rounded-xl bg-amber-50 p-3">
              <p className="text-xs text-amber-700">Активні hold</p>
              <p className="mt-1 text-xl font-bold text-amber-900">{summary.hold_count}</p>
            </div>
            <div className="rounded-xl bg-rose-50 p-3">
              <p className="text-xs text-rose-700">Скасовано / Протухли</p>
              <p className="mt-1 text-xl font-bold text-rose-900">
                {summary.cancelled_count} / {summary.expired_count}
              </p>
            </div>
            <div className="rounded-xl bg-sky-50 p-3">
              <p className="text-xs text-sky-700">Оплати (completed)</p>
              <p className="mt-1 text-xl font-bold text-sky-900">
                {summary.completed_payments_count}
              </p>
              <p className="text-xs text-sky-700">{summary.completed_payments_amount} ₴</p>
            </div>
            <div className="rounded-xl bg-stone-50 p-3">
              <p className="text-xs text-stone-500">Активних юнітів</p>
              <p className="mt-1 text-xl font-bold text-stone-900">
                {summary.active_units_count}
              </p>
            </div>
          </div>
        )}
      </section>

      <Alert error={error} />
      {infoMsg && <Alert variant="success" title="Виконано" message={infoMsg} />}

      {/* Перемикач Бронювання / Аудит */}
      <div className="flex gap-2 border-b border-stone-200 pb-3">
        <button
          type="button"
          onClick={() => handleSwitchTab("bookings")}
          className={`rounded-xl px-4 py-2 text-sm font-semibold ${
            activeTab === "bookings"
              ? "bg-emerald-700 text-white"
              : "border border-stone-200 bg-white text-stone-600 hover:bg-stone-100"
          }`}
        >
          Усі бронювання
        </button>
        <button
          type="button"
          onClick={() => handleSwitchTab("audit")}
          className={`rounded-xl px-4 py-2 text-sm font-semibold ${
            activeTab === "audit"
              ? "bg-emerald-700 text-white"
              : "border border-stone-200 bg-white text-stone-600 hover:bg-stone-100"
          }`}
        >
          Журнал аудиту (read-only)
        </button>
      </div>

      {activeTab === "bookings" ? (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-3 rounded-2xl border border-stone-200 bg-white p-4 sm:grid-cols-5">
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Статус</label>
              <select
                value={bStatus}
                onChange={(e) => setBStatus(e.target.value as BookingStatus | "")}
                className="w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
              >
                <option value="">Усі</option>
                <option value="hold">hold</option>
                <option value="confirmed">confirmed</option>
                <option value="cancelled">cancelled</option>
                <option value="expired">expired</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Unit ID</label>
              <input
                type="number"
                min={1}
                value={bUnitId}
                onChange={(e) => setBUnitId(e.target.value)}
                placeholder="Напр. 1"
                className="w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">User ID</label>
              <input
                type="number"
                min={1}
                value={bUserId}
                onChange={(e) => setBUserId(e.target.value)}
                placeholder="Напр. 3"
                className="w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Заїзд від</label>
              <input
                type="date"
                value={bDateFrom}
                onChange={(e) => setBDateFrom(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Заїзд до</label>
              <input
                type="date"
                value={bDateTo}
                onChange={(e) => setBDateTo(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
              />
            </div>
          </div>

          <DataTable
            columns={bookingColumns}
            rows={bookings}
            rowKey={(r) => r.id}
            loading={tableLoading}
            emptyText="Бронювань за обраними фільтрами не знайдено."
            page={page}
            totalPages={totalPages}
            total={total}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSortChange={handleSort}
            onPageChange={(p) => void loadTable(p)}
          />
        </div>
      ) : (
        <div className="space-y-4">
          <Alert
            variant="info"
            title="Append-only «чорна скринька» (лише читання)"
            message="Кожен перехід статусу фіксується бекендом автоматично. На рівні PostgreSQL роль glamping_app не має прав UPDATE та DELETE на таблицю booking_audit_logs."
          />

          <div className="flex flex-wrap gap-3 rounded-2xl border border-stone-200 bg-white p-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Booking ID</label>
              <input
                type="number"
                min={1}
                value={aBookingId}
                onChange={(e) => setABookingId(e.target.value)}
                placeholder="Напр. 1"
                className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Новий статус</label>
              <select
                value={aNewStatus}
                onChange={(e) => setANewStatus(e.target.value as BookingStatus | "")}
                className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
              >
                <option value="">Усі</option>
                <option value="hold">hold</option>
                <option value="confirmed">confirmed</option>
                <option value="cancelled">cancelled</option>
                <option value="expired">expired</option>
              </select>
            </div>
          </div>

          <DataTable
            columns={auditColumns}
            rows={auditLogs}
            rowKey={(r) => r.id}
            loading={tableLoading}
            emptyText="Записів аудиту поки немає."
            page={page}
            totalPages={totalPages}
            total={total}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSortChange={handleSort}
            onPageChange={(p) => void loadTable(p)}
          />
        </div>
      )}
    </div>
  );
}
