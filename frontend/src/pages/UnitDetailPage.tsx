import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { createBooking } from "../api/bookings";
import { getUnit } from "../api/catalog";
import { Alert } from "../components/Alert";
import { useAuth } from "../context/AuthContext";
import type { UnitItem } from "../types/api";

function getTodayKyivIso(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Kyiv" }).format(new Date());
}

export function UnitDetailPage() {
  const { unitId } = useParams<{ unitId: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const initialIn = searchParams.get("check_in_date") ?? "";
  const initialOut = searchParams.get("check_out_date") ?? "";

  const [checkInDate, setCheckInDate] = useState(initialIn);
  const [checkOutDate, setCheckOutDate] = useState(initialOut);
  const [unit, setUnit] = useState<UnitItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [validationMsg, setValidationMsg] = useState<string | null>(null);

  const todayIso = getTodayKyivIso();
  const numericId = Number(unitId);

  const fetchUnit = async (inDate?: string, outDate?: string) => {
    if (!Number.isInteger(numericId) || numericId <= 0) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await getUnit(
        numericId,
        inDate && outDate ? { check_in_date: inDate, check_out_date: outDate } : undefined
      );
      setUnit(data);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchUnit(initialIn || undefined, initialOut || undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [unitId]);

  const handleCheckPrice = (e: FormEvent) => {
    e.preventDefault();
    setValidationMsg(null);
    if (!checkInDate || !checkOutDate) {
      setValidationMsg("Оберіть дату заїзду та виїзду для перевірки доступності.");
      return;
    }
    if (checkOutDate <= checkInDate) {
      setValidationMsg("Дата виїзду має бути пізнішою за дату заїзду.");
      return;
    }
    setSearchParams({ check_in_date: checkInDate, check_out_date: checkOutDate });
    void fetchUnit(checkInDate, checkOutDate);
  };

  const handleReserveHold = async () => {
    setValidationMsg(null);
    setError(null);

    if (!checkInDate || !checkOutDate) {
      setValidationMsg("Спочатку оберіть дати заїзду та виїзду і натисніть «Перевірити дати».");
      return;
    }
    if (checkOutDate <= checkInDate) {
      setValidationMsg("Дата виїзду має бути пізнішою за дату заїзду.");
      return;
    }

    if (!user) {
      const target = `/units/${numericId}?check_in_date=${checkInDate}&check_out_date=${checkOutDate}`;
      navigate(`/login?next=${encodeURIComponent(target)}`);
      return;
    }

    setSubmitting(true);
    try {
      const booking = await createBooking({
        unit_id: numericId,
        check_in_date: checkInDate,
        check_out_date: checkOutDate,
        extra_service_ids: []
      });
      navigate(`/bookings/${booking.id}/checkout`);
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !unit) {
    return <div className="py-12 text-center text-sm text-stone-500">Завантаження юніта...</div>;
  }

  if (!unit) {
    return (
      <div className="space-y-4">
        <Alert error={error} title="Будиночок не знайдено" message="Перевірте посилання або поверніться до каталогу." />
        <Link to="/" className="inline-block text-sm font-medium text-emerald-700 hover:underline">
          ← Назад до каталогу
        </Link>
      </div>
    );
  }

  const nextParam = encodeURIComponent(
    checkInDate && checkOutDate
      ? `/units/${unit.id}?check_in_date=${checkInDate}&check_out_date=${checkOutDate}`
      : `/units/${unit.id}`
  );

  return (
    <div className="space-y-6">
      <Link to="/" className="inline-flex items-center text-sm font-medium text-emerald-800 hover:underline">
        ← Повернутися до каталогу
      </Link>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
            <img
              src={unit.image_path}
              alt={unit.name}
              className="aspect-[16/9] w-full object-cover"
            />
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6">
            <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
              {unit.location.name} · {unit.location.region}
            </p>
            <h1 className="mt-1 text-2xl font-bold text-stone-900">{unit.name}</h1>
            <p className="mt-1 text-sm text-stone-500">
              {unit.location.address} · Категорія «{unit.category.name}» (до {unit.category.capacity} гостей)
            </p>

            {unit.description && (
              <p className="mt-4 leading-relaxed text-stone-700">{unit.description}</p>
            )}

            {unit.location.description && (
              <div className="mt-4 rounded-xl bg-stone-50 p-4 text-sm text-stone-600">
                <p className="font-semibold text-stone-800">Про локацію:</p>
                <p className="mt-1">{unit.location.description}</p>
              </div>
            )}
          </div>
        </div>

        <aside className="space-y-4">
          <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
            <div className="flex items-baseline justify-between border-b border-stone-100 pb-4">
              <div>
                <span className="text-2xl font-bold text-stone-900">
                  {unit.category.base_price_per_night} ₴
                </span>
                <span className="text-sm text-stone-500"> / доба</span>
              </div>
              <span className="text-xs text-stone-500">14:00 — 12:00 (Kyiv)</span>
            </div>

            <form onSubmit={handleCheckPrice} className="mt-4 space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Дата заїзду</label>
                <input
                  type="date"
                  min={todayIso}
                  value={checkInDate}
                  onChange={(e) => setCheckInDate(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Дата виїзду</label>
                <input
                  type="date"
                  min={checkInDate || todayIso}
                  value={checkOutDate}
                  onChange={(e) => setCheckOutDate(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl border border-emerald-700 px-4 py-2 text-sm font-semibold text-emerald-800 hover:bg-emerald-50 disabled:opacity-50"
              >
                {loading ? "Перевірка..." : "Перевірити дати та розрахунок"}
              </button>
            </form>

            {validationMsg && (
              <div className="mt-3">
                <Alert variant="warning" title="Увага" message={validationMsg} />
              </div>
            )}
            {error ? (
              <div className="mt-3">
                <Alert error={error} />
              </div>
            ) : null}

            {unit.nights !== null && unit.estimated_total !== null && (
              <div className="mt-4 space-y-2 rounded-xl bg-stone-50 p-4 text-sm">
                <div className="flex justify-between">
                  <span className="text-stone-600">Період:</span>
                  <span className="font-medium">
                    {unit.check_in_date} → {unit.check_out_date}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-stone-600">Кількість ночей:</span>
                  <span className="font-medium">{unit.nights}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-stone-600">Статус на дати:</span>
                  <span
                    className={`font-semibold ${
                      unit.is_available ? "text-emerald-700" : "text-rose-700"
                    }`}
                  >
                    {unit.is_available ? "Вільно" : "Зайнято"}
                  </span>
                </div>
                <div className="flex justify-between border-t border-stone-200 pt-2 text-base font-bold text-stone-900">
                  <span>Разом до сплати:</span>
                  <span>{unit.estimated_total} ₴</span>
                </div>
              </div>
            )}

            <p className="mt-3 text-xs text-stone-500">
              Додаткові послуги поки не обираються (тимчасово недоступні). Після натискання «Забронювати» будиночок утримується за вами на 15 хвилин (hold).
            </p>

            {user ? (
              <button
                type="button"
                disabled={submitting || unit.is_available === false}
                onClick={() => void handleReserveHold()}
                className="mt-4 w-full rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {submitting ? "Створення утримання..." : "Забронювати (hold на 15 хв)"}
              </button>
            ) : (
              <Link
                to={`/login?next=${nextParam}`}
                className="mt-4 block w-full rounded-xl bg-emerald-700 px-4 py-2.5 text-center text-sm font-semibold text-white hover:bg-emerald-800"
              >
                Увійти, щоб забронювати
              </Link>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
