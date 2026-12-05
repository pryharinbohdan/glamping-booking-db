import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { cancelBooking, listMyBookings } from "../api/bookings";
import { Alert } from "../components/Alert";
import { HoldCountdown } from "../components/HoldCountdown";
import { StatusBadge } from "../components/StatusBadge";
import type { BookingItem, BookingStatus } from "../types/api";

export function MyBookingsPage() {
  const [bookings, setBookings] = useState<BookingItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<BookingStatus | "">("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [total, setTotal] = useState(0);
  const [expiredIds, setExpiredIds] = useState<Record<number, boolean>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);

  const loadBookings = useCallback(
    async (targetPage: number) => {
      setLoading(true);
      setError(null);
      try {
        const res = await listMyBookings({
          status: statusFilter,
          page: targetPage,
          page_size: 10,
          sort_by: "created_at",
          sort_order: "desc"
        });
        setBookings(res.items);
        setPage(res.page);
        setTotalPages(res.total_pages);
        setTotal(res.total);
        const initialExpired: Record<number, boolean> = {};
        for (const b of res.items) {
          if (b.status === "hold" && b.remaining_seconds <= 0) {
            initialExpired[b.id] = true;
          }
        }
        setExpiredIds(initialExpired);
      } catch (err) {
        setError(err);
      } finally {
        setLoading(false);
      }
    },
    [statusFilter]
  );

  useEffect(() => {
    void loadBookings(1);
  }, [loadBookings]);

  const handleCancel = async (bookingId: number) => {
    setBusyId(bookingId);
    setError(null);
    try {
      await cancelBooking(bookingId, "Скасовано клієнтом в особистому кабінеті");
      await loadBookings(page);
    } catch (err) {
      setError(err);
      await loadBookings(page);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-stone-900">Мої бронювання</h1>
          <p className="mt-1 text-sm text-stone-500">
            Усього записів: {total}. Оплата утримання (hold) доступна 15 хвилин; скасування — до 14:00 дня заїзду.
          </p>
        </div>

        <div className="flex items-center gap-2 text-sm">
          <label className="text-stone-600">Статус:</label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as BookingStatus | "")}
            className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">Усі статуси</option>
            <option value="hold">Утримання (hold)</option>
            <option value="confirmed">Підтверджені</option>
            <option value="cancelled">Скасовані</option>
            <option value="expired">Прострочені</option>
          </select>
        </div>
      </div>

      <Alert error={error} />

      {loading ? (
        <div className="py-10 text-center text-sm text-stone-500">Завантаження бронювань...</div>
      ) : bookings.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-10 text-center">
          <p className="text-base font-medium text-stone-700">Бронювань поки немає.</p>
          <Link
            to="/"
            className="mt-4 inline-block rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800"
          >
            Перейти до каталогу
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((b) => {
            const isHoldLocallyExpired = b.status === "hold" && Boolean(expiredIds[b.id]);
            const visualStatus: BookingStatus = isHoldLocallyExpired ? "expired" : b.status;
            const canPay = b.status === "hold" && !isHoldLocallyExpired;
            const canCancel = (b.status === "hold" && !isHoldLocallyExpired) || b.status === "confirmed";

            return (
              <div
                key={b.id}
                className="flex flex-col gap-4 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
              >
                <img
                  src={b.unit.image_path}
                  alt={b.unit.name}
                  className="h-24 w-full rounded-xl object-cover sm:w-36"
                />

                <div className="flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-stone-400">#{b.id}</span>
                    <StatusBadge status={visualStatus} />
                    <span className="text-xs text-stone-500">
                      {b.unit.location.name} ({b.unit.location.region})
                    </span>
                  </div>

                  <h2 className="text-lg font-bold text-stone-900">
                    <Link to={`/units/${b.unit_id}`} className="hover:text-emerald-800">
                      {b.unit.name}
                    </Link>
                  </h2>

                  <p className="text-sm text-stone-600">
                    {b.check_in_date} (14:00) → {b.check_out_date} (12:00) · {b.nights} ночей ·{" "}
                    <b className="text-stone-900">{b.total_amount} ₴</b>
                  </p>

                  {b.status === "hold" && (
                    <div className="pt-1">
                      <HoldCountdown
                        remainingSeconds={b.remaining_seconds}
                        onExpire={() =>
                          setExpiredIds((prev) => ({ ...prev, [b.id]: true }))
                        }
                      />
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap gap-2 sm:flex-col sm:items-end">
                  {canPay && (
                    <Link
                      to={`/bookings/${b.id}/checkout`}
                      className="rounded-xl bg-emerald-700 px-4 py-2 text-center text-sm font-semibold text-white hover:bg-emerald-800"
                    >
                      Оплатити
                    </Link>
                  )}
                  {canCancel && (
                    <button
                      type="button"
                      disabled={busyId === b.id}
                      onClick={() => void handleCancel(b.id)}
                      className="rounded-xl border border-rose-300 px-4 py-2 text-sm font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-50"
                    >
                      {busyId === b.id ? "Скасування..." : "Скасувати"}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => void loadBookings(page - 1)}
            className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:opacity-40"
          >
            Назад
          </button>
          <span className="px-2 text-sm text-stone-600">
            Сторінка {page} з {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => void loadBookings(page + 1)}
            className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:opacity-40"
          >
            Далі
          </button>
        </div>
      )}
    </div>
  );
}
