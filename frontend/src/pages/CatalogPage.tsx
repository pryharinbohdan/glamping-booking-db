import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { listCategories, listLocations, listUnits } from "../api/catalog";
import { Alert } from "../components/Alert";
import type { CategoryItem, LocationItem, SortOrder, UnitItem } from "../types/api";

function getTodayKyivIso(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Kyiv" }).format(new Date());
}

export function CatalogPage() {
  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [categories, setCategories] = useState<CategoryItem[]>([]);
  const [units, setUnits] = useState<UnitItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);

  const [search, setSearch] = useState("");
  const [locationId, setLocationId] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [guests, setGuests] = useState("");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [checkInDate, setCheckInDate] = useState("");
  const [checkOutDate, setCheckOutDate] = useState("");
  const [sortBy, setSortBy] = useState("id");
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc");
  const [page, setPage] = useState(1);

  const [appliedDates, setAppliedDates] = useState<{ checkIn?: string; checkOut?: string }>({});
  const [dateWarning, setDateWarning] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);

  const todayIso = getTodayKyivIso();

  useEffect(() => {
    void (async () => {
      try {
        const [locRes, catRes] = await Promise.all([listLocations(), listCategories()]);
        setLocations(locRes.items);
        setCategories(catRes.items);
      } catch {
        // Якщо довідники не завантажилися, основний список покаже детальну помилку.
      }
    })();
  }, []);

  const loadUnits = async (targetPage: number, overrideDates?: { checkIn?: string; checkOut?: string }) => {
    const activeDates = overrideDates ?? appliedDates;
    setLoading(true);
    setError(null);

    try {
      const res = await listUnits({
        search: search.trim() || undefined,
        location_id: locationId ? Number(locationId) : undefined,
        category_id: categoryId ? Number(categoryId) : undefined,
        guests: guests ? Number(guests) : undefined,
        min_price: minPrice.trim() || undefined,
        max_price: maxPrice.trim() || undefined,
        check_in_date: activeDates.checkIn,
        check_out_date: activeDates.checkOut,
        page: targetPage,
        page_size: 6,
        sort_by: sortBy,
        sort_order: sortOrder
      });
      setUnits(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
      setPage(res.page);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadUnits(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sortBy, sortOrder]);

  const handleApplyFilters = (e: FormEvent) => {
    e.preventDefault();
    setDateWarning(null);

    if ((checkInDate && !checkOutDate) || (!checkInDate && checkOutDate)) {
      setDateWarning("Вкажіть обидві дати — дату заїзду та дату виїзду.");
      return;
    }
    if (checkInDate && checkOutDate && checkOutDate <= checkInDate) {
      setDateWarning("Дата виїзду має бути пізнішою за дату заїзду.");
      return;
    }

    const nextDates =
      checkInDate && checkOutDate
        ? { checkIn: checkInDate, checkOut: checkOutDate }
        : {};
    setAppliedDates(nextDates);
    void loadUnits(1, nextDates);
  };

  const handleReset = () => {
    setSearch("");
    setLocationId("");
    setCategoryId("");
    setGuests("");
    setMinPrice("");
    setMaxPrice("");
    setCheckInDate("");
    setCheckOutDate("");
    setDateWarning(null);
    setAppliedDates({});
    setSortBy("id");
    setSortOrder("asc");
    void loadUnits(1, {});
  };

  const buildUnitLink = (unitId: number) => {
    if (appliedDates.checkIn && appliedDates.checkOut) {
      return `/units/${unitId}?check_in_date=${appliedDates.checkIn}&check_out_date=${appliedDates.checkOut}`;
    }
    return `/units/${unitId}`;
  };

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-gradient-to-br from-emerald-900 to-emerald-700 p-6 text-white shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold sm:text-3xl">
          Екоглемпінги та купольні будинки України
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-emerald-100">
          Оберіть дати проживання (заїзд з 14:00, виїзд до 12:00 за київським часом), щоб одразу побачити вільні обʼєкти та точну вартість за весь період.
        </p>

        <form
          onSubmit={handleApplyFilters}
          className="mt-6 grid grid-cols-1 gap-3 rounded-xl bg-white p-4 text-stone-800 shadow md:grid-cols-4"
        >
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Заїзд (з 14:00)</label>
            <input
              type="date"
              min={todayIso}
              value={checkInDate}
              onChange={(e) => setCheckInDate(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Виїзд (до 12:00)</label>
            <input
              type="date"
              min={checkInDate || todayIso}
              value={checkOutDate}
              onChange={(e) => setCheckOutDate(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Локація</label>
            <select
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            >
              <option value="">Усі локації</option>
              {locations.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.name} ({loc.region})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Категорія</label>
            <select
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            >
              <option value="">Усі категорії</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name} (до {cat.capacity} ос.)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Пошук за назвою</label>
            <input
              type="text"
              placeholder="Напр. Хвоя або Купол"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">Мін. гостей</label>
            <input
              type="number"
              min={1}
              max={50}
              placeholder="2"
              value={guests}
              onChange={(e) => setGuests(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Ціна від</label>
              <input
                type="number"
                min={0}
                placeholder="1000"
                value={minPrice}
                onChange={(e) => setMinPrice(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">Ціна до</label>
              <input
                type="number"
                min={0}
                placeholder="5000"
                value={maxPrice}
                onChange={(e) => setMaxPrice(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
              />
            </div>
          </div>

          <div className="flex items-end gap-2">
            <button
              type="submit"
              className="flex-1 rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800"
            >
              Знайти
            </button>
            <button
              type="button"
              onClick={handleReset}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium text-stone-600 hover:bg-stone-100"
            >
              Скинути
            </button>
          </div>
        </form>
      </section>

      {dateWarning && <Alert variant="warning" title="Перевірте дати" message={dateWarning} />}
      <Alert error={error} />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-stone-600">
          Знайдено обʼєктів: <span className="font-semibold text-stone-900">{total}</span>
          {appliedDates.checkIn && appliedDates.checkOut && (
            <span className="ml-2 rounded-md bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-800">
              Лише вільні на {appliedDates.checkIn} — {appliedDates.checkOut}
            </span>
          )}
        </p>

        <div className="flex items-center gap-2 text-sm">
          <label className="text-stone-500">Сортування:</label>
          <select
            value={`${sortBy}:${sortOrder}`}
            onChange={(e) => {
              const [field, order] = e.target.value.split(":");
              setSortBy(field);
              setSortOrder(order as SortOrder);
            }}
            className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="id:asc">За замовчуванням</option>
            <option value="price:asc">Ціна: від дешевших</option>
            <option value="price:desc">Ціна: від дорожчих</option>
            <option value="name:asc">Назва: А → Я</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-80 animate-pulse rounded-2xl bg-stone-200" />
          ))}
        </div>
      ) : units.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-10 text-center">
          <p className="text-base font-medium text-stone-700">
            На обрані умови вільних будиночків не знайдено.
          </p>
          <p className="mt-1 text-sm text-stone-500">
            Спробуйте змінити дати заїзду або скинути фільтри.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {units.map((unit) => (
            <article
              key={unit.id}
              className="flex flex-col overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm transition hover:shadow-md"
            >
              <Link to={buildUnitLink(unit.id)} className="block aspect-[16/10] bg-stone-100">
                <img
                  src={unit.image_path}
                  alt={unit.name}
                  className="h-full w-full object-cover"
                />
              </Link>
              <div className="flex flex-1 flex-col p-5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-emerald-700">
                      {unit.location.name} · {unit.location.region}
                    </p>
                    <h2 className="mt-1 text-lg font-bold text-stone-900">
                      <Link to={buildUnitLink(unit.id)} className="hover:text-emerald-800">
                        {unit.name}
                      </Link>
                    </h2>
                  </div>
                </div>

                <p className="mt-1 text-xs text-stone-500">
                  {unit.category.name} · до {unit.category.capacity} гостей
                </p>
                {unit.description && (
                  <p className="mt-2 line-clamp-2 text-sm text-stone-600">{unit.description}</p>
                )}

                <div className="mt-auto pt-4">
                  <div className="flex items-baseline justify-between border-t border-stone-100 pt-3">
                    <div>
                      <span className="text-lg font-bold text-stone-900">
                        {unit.category.base_price_per_night} ₴
                      </span>
                      <span className="text-xs text-stone-500"> / доба</span>
                    </div>
                    {unit.estimated_total !== null && unit.nights !== null && (
                      <div className="text-right">
                        <p className="text-xs text-stone-500">За {unit.nights} ночей:</p>
                        <p className="text-sm font-bold text-emerald-800">{unit.estimated_total} ₴</p>
                      </div>
                    )}
                  </div>

                  <Link
                    to={buildUnitLink(unit.id)}
                    className="mt-3 block w-full rounded-xl bg-emerald-700 px-4 py-2 text-center text-sm font-semibold text-white hover:bg-emerald-800"
                  >
                    Детальніше та бронювання
                  </Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => void loadUnits(page - 1)}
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
            onClick={() => void loadUnits(page + 1)}
            className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm disabled:opacity-40"
          >
            Далі
          </button>
        </div>
      )}
    </div>
  );
}
