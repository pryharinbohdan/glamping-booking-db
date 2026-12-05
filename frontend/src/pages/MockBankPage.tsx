import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { getBooking } from "../api/bookings";
import { sendMockWebhook } from "../api/payments";
import { Alert } from "../components/Alert";
import { HoldCountdown } from "../components/HoldCountdown";
import { StatusBadge } from "../components/StatusBadge";
import type { BookingItem, MockWebhookResponse } from "../types/api";

export function MockBankPage() {
  const { transactionRef } = useParams<{ transactionRef: string }>();
  const [searchParams] = useSearchParams();
  const bookingIdParam = searchParams.get("bookingId");
  const bookingId = bookingIdParam ? Number(bookingIdParam) : null;

  const [booking, setBooking] = useState<BookingItem | null>(null);
  const [failureReason, setFailureReason] = useState("Недостатньо коштів на картці");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<MockWebhookResponse | null>(null);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    if (!bookingId || !Number.isInteger(bookingId)) return;
    void (async () => {
      try {
        const data = await getBooking(bookingId);
        setBooking(data);
      } catch {
        // Сторінка банку може працювати і без деталей броні, маючи лише transactionRef.
      }
    })();
  }, [bookingId]);

  const handleOutcome = async (outcome: "success" | "fail") => {
    if (!transactionRef) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await sendMockWebhook({
        transaction_ref: transactionRef,
        outcome,
        failure_reason: outcome === "fail" ? failureReason.trim() || undefined : undefined
      });
      setResult(res);
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex items-center justify-between border-b border-stone-100 pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-sky-700">
              Тестовий еквайринг (2-кроковий Mock Gateway)
            </p>
            <h1 className="mt-1 text-xl font-bold text-stone-900">Імітатор банку</h1>
          </div>
          {booking && booking.status === "hold" && (
            <HoldCountdown remainingSeconds={booking.remaining_seconds} />
          )}
        </div>

        <div className="mt-4 space-y-1.5 rounded-xl bg-stone-50 p-4 text-sm">
          <p className="text-stone-600">
            Transaction Ref:{" "}
            <span className="break-all font-mono text-xs text-stone-900">{transactionRef}</span>
          </p>
          {booking && (
            <>
              <p className="text-stone-600">
                Обʼєкт: <b className="text-stone-900">{booking.unit.name}</b> ({booking.check_in_date} →{" "}
                {booking.check_out_date})
              </p>
              <p className="text-stone-600">
                Сума платежу: <b className="text-lg text-stone-900">{booking.total_amount} ₴</b>
              </p>
            </>
          )}
        </div>

        <div className="mt-4">
          <Alert error={error} />
        </div>

        {result ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-xl border border-stone-200 bg-stone-50 p-4 text-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-stone-800">Статус транзакції:</span>
                <StatusBadge status={result.transaction.status} />
              </div>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-stone-800">Статус бронювання:</span>
                <StatusBadge status={result.booking_status} />
              </div>
              {result.transaction.failure_reason && (
                <p className="mt-2 text-rose-700">
                  Причина відмови: {result.transaction.failure_reason}
                </p>
              )}
            </div>

            {result.transaction.status === "completed" ? (
              <Alert
                variant="success"
                title="Оплата пройшла успішно!"
                message="Бронювання переведено в статус confirmed, запис зафіксовано в журналі аудиту."
              />
            ) : (
              <Alert
                variant="warning"
                title="Оплату відхилено банком"
                message="Бронювання лишається в утриманні (hold). Ви можете повернутися та спробувати оплатити ще раз, доки не спливли 15 хвилин."
              />
            )}

            <div className="flex flex-wrap gap-3">
              {result.transaction.status === "failed" && bookingId && (
                <Link
                  to={`/bookings/${bookingId}/checkout`}
                  className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800"
                >
                  Повернутися до оплати
                </Link>
              )}
              <Link
                to="/bookings/my"
                className="rounded-xl border border-stone-300 bg-white px-4 py-2 text-sm font-semibold text-stone-800 hover:bg-stone-100"
              >
                Перейти до «Мої бронювання»
              </Link>
            </div>
          </div>
        ) : (
          <div className="mt-6 space-y-4">
            <button
              type="button"
              disabled={submitting}
              onClick={() => void handleOutcome("success")}
              className="w-full rounded-xl bg-emerald-700 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
            >
              {submitting ? "Надсилання webhook..." : "Підтвердити оплату (Webhook: success)"}
            </button>

            <div className="rounded-xl border border-stone-200 p-4 space-y-3">
              <label className="block text-xs font-medium text-stone-600">
                Причина тестової відмови (для сценарію fail)
              </label>
              <input
                type="text"
                value={failureReason}
                onChange={(e) => setFailureReason(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <button
                type="button"
                disabled={submitting}
                onClick={() => void handleOutcome("fail")}
                className="w-full rounded-xl border border-rose-300 bg-rose-50 px-4 py-2.5 text-sm font-semibold text-rose-800 hover:bg-rose-100 disabled:opacity-50"
              >
                Відхилити оплату (Webhook: fail)
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="text-center">
        <Link to="/bookings/my" className="text-sm text-stone-500 hover:underline">
          Перейти до моїх бронювань
        </Link>
      </div>
    </div>
  );
}
