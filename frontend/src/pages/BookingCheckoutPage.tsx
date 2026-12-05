import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { cancelBooking, getBooking } from "../api/bookings";
import { initiatePayment } from "../api/payments";
import { Alert } from "../components/Alert";
import { HoldCountdown } from "../components/HoldCountdown";
import { StatusBadge } from "../components/StatusBadge";
import type { BookingItem } from "../types/api";

export function BookingCheckoutPage() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const navigate = useNavigate();
  const numericId = Number(bookingId);

  const [booking, setBooking] = useState<BookingItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [holdExpiredLocally, setHoldExpiredLocally] = useState(false);
  const [cancelReason, setCancelReason] = useState("");
  const [error, setError] = useState<unknown>(null);

  const loadBooking = useCallback(async () => {
    if (!Number.isInteger(numericId) || numericId <= 0) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await getBooking(numericId);
      setBooking(data);
      setHoldExpiredLocally(data.status === "hold" && data.remaining_seconds <= 0);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [numericId]);

  useEffect(() => {
    void loadBooking();
  }, [loadBooking]);

  const handlePay = async () => {
    if (!booking) return;
    setActionLoading(true);
    setError(null);
    try {
      const tx = await initiatePayment(booking.id);
      navigate(`/payments/mock/${tx.transaction_ref}?bookingId=${booking.id}`);
    } catch (err) {
      setError(err);
      void loadBooking();
    } finally {
      setActionLoading(false);
    }
  };

  const handleCancel = async () => {
    if (!booking) return;
    setActionLoading(true);
    setError(null);
    try {
      const updated = await cancelBooking(booking.id, cancelReason.trim() || undefined);
      setBooking(updated);
    } catch (err) {
      setError(err);
      void loadBooking();
    } finally {
      setActionLoading(false);
    }
  };

  if (loading && !booking) {
    return <div className="py-12 text-center text-sm text-stone-500">Завантаження бронювання...</div>;
  }

  if (!booking) {
    return (
      <div className="mx-auto max-w-2xl space-y-4">
        <Alert error={error} title="Бронювання недоступне" />
        <Link to="/bookings/my" className="text-sm font-medium text-emerald-700 hover:underline">
          ← До моїх бронювань
        </Link>
      </div>
    );
  }

  const canPay = booking.status === "hold" && !holdExpiredLocally;
  const effectiveStatus =
    booking.status === "hold" && holdExpiredLocally ? "expired" : booking.status;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-stone-500">
            Бронювання #{booking.id}
          </p>
          <h1 className="text-2xl font-bold text-stone-900">Оформлення та оплата</h1>
        </div>
        <StatusBadge status={effectiveStatus} />
      </div>

      <Alert error={error} />

      <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col gap-4 sm:flex-row">
          <img
            src={booking.unit.image_path}
            alt={booking.unit.name}
            className="h-32 w-full rounded-xl object-cover sm:w-44"
          />
          <div className="flex-1 space-y-1">
            <p className="text-xs font-semibold uppercase text-emerald-700">
              {booking.unit.location.name} · {booking.unit.location.region}
            </p>
            <h2 className="text-lg font-bold text-stone-900">{booking.unit.name}</h2>
            <p className="text-sm text-stone-600">
              Заїзд: <b>{booking.check_in_date}</b> (з 14:00) → Виїзд:{" "}
              <b>{booking.check_out_date}</b> (до 12:00)
            </p>
            <p className="text-sm text-stone-600">
              Ночей: <b>{booking.nights}</b> · Фіксована сума:{" "}
              <b className="text-stone-900">{booking.total_amount} ₴</b>
            </p>
          </div>
        </div>

        {booking.status === "hold" && (
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-stone-200 bg-stone-50 p-4">
            <div className="text-sm text-stone-700">
              {holdExpiredLocally
                ? "15-хвилинне утримання завершилося. Будиночок знову доступний для бронювання."
                : "Слот тимчасово утримується за вами. Завершіть оплату до обнулення таймера:"}
            </div>
            <HoldCountdown
              remainingSeconds={booking.remaining_seconds}
              onExpire={() => setHoldExpiredLocally(true)}
            />
          </div>
        )}

        {booking.status === "confirmed" && (
          <div className="mt-5">
            <Alert
              variant="success"
              title="Оплату підтверджено"
              message="Ваше бронювання успішно підтверджено. Чекаємо на вас у день заїзду з 14:00!"
            />
          </div>
        )}

        {canPay ? (
          <div className="mt-6 space-y-4">
            <button
              type="button"
              disabled={actionLoading}
              onClick={() => void handlePay()}
              className="w-full rounded-xl bg-emerald-700 px-5 py-3 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
            >
              {actionLoading ? "Перехід до банку..." : `Перейти до оплати (${booking.total_amount} ₴)`}
            </button>

            <div className="border-t border-stone-100 pt-4">
              <label className="mb-1 block text-xs font-medium text-stone-500">
                Скасувати утримання (причина необовʼязкова)
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={cancelReason}
                  onChange={(e) => setCancelReason(e.target.value)}
                  placeholder="Напр. Змінилися плани"
                  className="flex-1 rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
                <button
                  type="button"
                  disabled={actionLoading}
                  onClick={() => void handleCancel()}
                  className="rounded-lg border border-rose-300 px-4 py-2 text-sm font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-50"
                >
                  Скасувати
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/bookings/my"
              className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800"
            >
              Мої бронювання
            </Link>
            <Link
              to={`/units/${booking.unit_id}`}
              className="rounded-xl border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-100"
            >
              Забронювати знову
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
