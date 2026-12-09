import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  managerCreateCategory,
  managerCreateLocation,
  managerCreateUnit,
  managerDeleteCategory,
  managerDeleteLocation,
  managerDeleteUnit,
  managerListCategories,
  managerListLocations,
  managerListUnits,
  managerUpdateCategory,
  managerUpdateLocation,
  managerUpdateUnit,
  type DeleteResult
} from "../../api/manager";
import { Alert } from "../../components/Alert";
import { DataTable, type Column } from "../../components/DataTable";
import type { CategoryItem, LocationItem, SortOrder, UnitItem } from "../../types/api";

type InventoryTab = "units" | "locations" | "categories";

const PRESET_IMAGES = [
  "/media/units/unit-1.webp",
  "/media/units/unit-2.webp",
  "/media/units/unit-3.webp",
  "/media/units/unit-4.webp",
  "/media/units/unit-5.webp",
  "/media/units/unit-6.webp"
];

function ActiveBadge({ active }: { active: boolean }) {
  return active ? (
    <span className="inline-flex rounded-full border border-emerald-200 bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
      Активний
    </span>
  ) : (
    <span className="inline-flex rounded-full border border-stone-300 bg-stone-200 px-2.5 py-0.5 text-xs font-semibold text-stone-700">
      Деактивовано
    </span>
  );
}

export function ManagerInventoryPage() {
  const [tab, setTab] = useState<InventoryTab>("units");
  const [includeInactive, setIncludeInactive] = useState(true);
  const [search, setSearch] = useState("");
  const [filterLocationId, setFilterLocationId] = useState("");
  const [filterCategoryId, setFilterCategoryId] = useState("");

  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [sortBy, setSortBy] = useState("id");
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc");
  const [loading, setLoading] = useState(true);

  const [units, setUnits] = useState<UnitItem[]>([]);
  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [categories, setCategories] = useState<CategoryItem[]>([]);
  const [allLocations, setAllLocations] = useState<LocationItem[]>([]);
  const [allCategories, setAllCategories] = useState<CategoryItem[]>([]);

  const [error, setError] = useState<unknown>(null);
  const [deleteBanner, setDeleteBanner] = useState<DeleteResult | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Стан форми створення/редагування
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);

  // Поля локації
  const [locName, setLocName] = useState("");
  const [locRegion, setLocRegion] = useState("");
  const [locAddress, setLocAddress] = useState("");
  const [locDesc, setLocDesc] = useState("");
  const [locActive, setLocActive] = useState(true);

  // Поля категорії
  const [catName, setCatName] = useState("");
  const [catPrice, setCatPrice] = useState("2000.00");
  const [catCapacity, setCatCapacity] = useState("2");
  const [catDesc, setCatDesc] = useState("");
  const [catActive, setCatActive] = useState(true);

  // Поля юніта
  const [unitLocationId, setUnitLocationId] = useState("");
  const [unitCategoryId, setUnitCategoryId] = useState("");
  const [unitName, setUnitName] = useState("");
  const [unitDesc, setUnitDesc] = useState("");
  const [unitImagePath, setUnitImagePath] = useState(PRESET_IMAGES[0]);
  const [unitActive, setUnitActive] = useState(true);

  const refreshReferences = useCallback(async () => {
    try {
      const [locRes, catRes] = await Promise.all([
        managerListLocations({
          include_inactive: true,
          page: 1,
          page_size: 100,
          sort_by: "id",
          sort_order: "asc"
        }),
        managerListCategories({
          include_inactive: true,
          page: 1,
          page_size: 100,
          sort_by: "id",
          sort_order: "asc"
        })
      ]);
      setAllLocations(locRes.items);
      setAllCategories(catRes.items);
    } catch {
      // Ігноруємо, основний запит покаже помилку.
    }
  }, []);

  useEffect(() => {
    void refreshReferences();
  }, [refreshReferences]);

  const loadData = useCallback(
    async (targetPage: number) => {
      setLoading(true);
      setError(null);
      try {
        if (tab === "units") {
          const res = await managerListUnits({
            include_inactive: includeInactive,
            location_id: filterLocationId ? Number(filterLocationId) : undefined,
            category_id: filterCategoryId ? Number(filterCategoryId) : undefined,
            search: search.trim() || undefined,
            page: targetPage,
            page_size: 10,
            sort_by: sortBy,
            sort_order: sortOrder
          });
          setUnits(res.items);
          setTotal(res.total);
          setTotalPages(res.total_pages);
          setPage(res.page);
        } else if (tab === "locations") {
          const res = await managerListLocations({
            include_inactive: includeInactive,
            search: search.trim() || undefined,
            page: targetPage,
            page_size: 10,
            sort_by: sortBy,
            sort_order: sortOrder
          });
          setLocations(res.items);
          setTotal(res.total);
          setTotalPages(res.total_pages);
          setPage(res.page);
        } else {
          const res = await managerListCategories({
            include_inactive: includeInactive,
            page: targetPage,
            page_size: 10,
            sort_by: sortBy,
            sort_order: sortOrder
          });
          setCategories(res.items);
          setTotal(res.total);
          setTotalPages(res.total_pages);
          setPage(res.page);
        }
      } catch (err) {
        setError(err);
      } finally {
        setLoading(false);
      }
    },
    [tab, includeInactive, filterLocationId, filterCategoryId, search, sortBy, sortOrder]
  );

  useEffect(() => {
    void loadData(1);
  }, [loadData]);

  const handleSwitchTab = (nextTab: InventoryTab) => {
    setTab(nextTab);
    setFormOpen(false);
    setEditingId(null);
    setSortBy("id");
    setSortOrder("asc");
    setPage(1);
    setSearch("");
    setDeleteBanner(null);
    setSuccessMsg(null);
  };

  const handleSort = (key: string) => {
    if (sortBy === key) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(key);
      setSortOrder("asc");
    }
  };

  const openCreateForm = () => {
    setEditingId(null);
    setDeleteBanner(null);
    setSuccessMsg(null);
    setError(null);

    if (tab === "locations") {
      setLocName("");
      setLocRegion("");
      setLocAddress("");
      setLocDesc("");
      setLocActive(true);
    } else if (tab === "categories") {
      setCatName("");
      setCatPrice("2000.00");
      setCatCapacity("2");
      setCatDesc("");
      setCatActive(true);
    } else {
      setUnitLocationId(allLocations[0] ? String(allLocations[0].id) : "");
      setUnitCategoryId(allCategories[0] ? String(allCategories[0].id) : "");
      setUnitName("");
      setUnitDesc("");
      setUnitImagePath(PRESET_IMAGES[0]);
      setUnitActive(true);
    }
    setFormOpen(true);
  };

  const openEditLocation = (loc: LocationItem) => {
    setEditingId(loc.id);
    setLocName(loc.name);
    setLocRegion(loc.region);
    setLocAddress(loc.address);
    setLocDesc(loc.description ?? "");
    setLocActive(loc.is_active);
    setFormOpen(true);
  };

  const openEditCategory = (cat: CategoryItem) => {
    setEditingId(cat.id);
    setCatName(cat.name);
    setCatPrice(cat.base_price_per_night);
    setCatCapacity(String(cat.capacity));
    setCatDesc(cat.description ?? "");
    setCatActive(cat.is_active);
    setFormOpen(true);
  };

  const openEditUnit = (unit: UnitItem) => {
    setEditingId(unit.id);
    setUnitLocationId(String(unit.location_id));
    setUnitCategoryId(String(unit.category_id));
    setUnitName(unit.name);
    setUnitDesc(unit.description ?? "");
    setUnitImagePath(unit.image_path);
    setUnitActive(unit.is_active);
    setFormOpen(true);
  };

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setDeleteBanner(null);
    setSuccessMsg(null);

    try {
      if (tab === "locations") {
        const payload = {
          name: locName,
          region: locRegion,
          address: locAddress,
          description: locDesc.trim() || null,
          is_active: locActive
        };
        if (editingId === null) {
          await managerCreateLocation(payload);
          setSuccessMsg("Локацію успішно створено.");
        } else {
          await managerUpdateLocation(editingId, payload);
          setSuccessMsg(`Локацію #${editingId} оновлено.`);
        }
      } else if (tab === "categories") {
        const payload = {
          name: catName,
          base_price_per_night: catPrice,
          capacity: Number(catCapacity),
          description: catDesc.trim() || null,
          is_active: catActive
        };
        if (editingId === null) {
          await managerCreateCategory(payload);
          setSuccessMsg("Категорію успішно створено.");
        } else {
          await managerUpdateCategory(editingId, payload);
          setSuccessMsg(`Категорію #${editingId} оновлено.`);
        }
      } else {
        const payload = {
          location_id: Number(unitLocationId),
          category_id: Number(unitCategoryId),
          name: unitName,
          description: unitDesc.trim() || null,
          image_path: unitImagePath,
          is_active: unitActive
        };
        if (editingId === null) {
          await managerCreateUnit(payload);
          setSuccessMsg("Будиночок (юніт) успішно створено.");
        } else {
          await managerUpdateUnit(editingId, payload);
          setSuccessMsg(`Юніт #${editingId} оновлено.`);
        }
      }

      setFormOpen(false);
      setEditingId(null);
      await refreshReferences();
      await loadData(page);
    } catch (err) {
      setError(err);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number, label: string) => {
    if (!window.confirm(`Виконати видалення/деактивацію для "${label}" (#${id})?`)) {
      return;
    }
    setError(null);
    setSuccessMsg(null);
    setDeleteBanner(null);
    try {
      const res =
        tab === "locations"
          ? await managerDeleteLocation(id)
          : tab === "categories"
            ? await managerDeleteCategory(id)
            : await managerDeleteUnit(id);
      setDeleteBanner(res);
      await refreshReferences();
      await loadData(page);
    } catch (err) {
      setError(err);
    }
  };

  const locationColumns: Column<LocationItem>[] = [
    { key: "id", header: "ID", sortKey: "id", render: (r) => <span className="font-mono">#{r.id}</span> },
    {
      key: "name",
      header: "Назва та адреса",
      sortKey: "name",
      render: (r) => (
        <div>
          <p className="font-semibold text-stone-900">{r.name}</p>
          <p className="text-xs text-stone-500">{r.address}</p>
        </div>
      )
    },
    { key: "region", header: "Регіон", sortKey: "region", render: (r) => r.region },
    { key: "is_active", header: "Статус", render: (r) => <ActiveBadge active={r.is_active} /> },
    {
      key: "actions",
      header: "Дії",
      render: (r) => (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => openEditLocation(r)}
            className="rounded-lg border border-stone-300 px-2.5 py-1 text-xs font-medium hover:bg-stone-100"
          >
            Редагувати
          </button>
          <button
            type="button"
            onClick={() => void handleDelete(r.id, r.name)}
            className="rounded-lg border border-rose-300 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
          >
            Видалити
          </button>
        </div>
      )
    }
  ];

  const categoryColumns: Column<CategoryItem>[] = [
    { key: "id", header: "ID", sortKey: "id", render: (r) => <span className="font-mono">#{r.id}</span> },
    {
      key: "name",
      header: "Категорія",
      sortKey: "name",
      render: (r) => <span className="font-semibold text-stone-900">{r.name}</span>
    },
    {
      key: "price",
      header: "Ціна / доба",
      sortKey: "base_price_per_night",
      render: (r) => <span className="font-semibold">{r.base_price_per_night} ₴</span>
    },
    {
      key: "capacity",
      header: "Місткість",
      sortKey: "capacity",
      render: (r) => `${r.capacity} ос.`
    },
    { key: "is_active", header: "Статус", render: (r) => <ActiveBadge active={r.is_active} /> },
    {
      key: "actions",
      header: "Дії",
      render: (r) => (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => openEditCategory(r)}
            className="rounded-lg border border-stone-300 px-2.5 py-1 text-xs font-medium hover:bg-stone-100"
          >
            Редагувати
          </button>
          <button
            type="button"
            onClick={() => void handleDelete(r.id, r.name)}
            className="rounded-lg border border-rose-300 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
          >
            Видалити
          </button>
        </div>
      )
    }
  ];

  const unitColumns: Column<UnitItem>[] = [
    { key: "id", header: "ID", sortKey: "id", render: (r) => <span className="font-mono">#{r.id}</span> },
    {
      key: "name",
      header: "Юніт",
      sortKey: "name",
      render: (r) => (
        <div className="flex items-center gap-3">
          <img src={r.image_path} alt={r.name} className="h-10 w-14 rounded-lg object-cover" />
          <div>
            <p className="font-semibold text-stone-900">{r.name}</p>
            <p className="font-mono text-[11px] text-stone-400">{r.image_path}</p>
          </div>
        </div>
      )
    },
    {
      key: "location",
      header: "Локація",
      render: (r) => (
        <div>
          <span>{r.location.name}</span>
          {!r.location.is_active && (
            <span className="ml-1.5 text-xs text-rose-600">(локація неактивна)</span>
          )}
        </div>
      )
    },
    {
      key: "category",
      header: "Категорія / Тариф",
      sortKey: "price",
      render: (r) => (
        <div>
          <p>{r.category.name}</p>
          <p className="text-xs text-stone-500">
            {r.category.base_price_per_night} ₴ · до {r.category.capacity} ос.
          </p>
        </div>
      )
    },
    { key: "is_active", header: "Статус", render: (r) => <ActiveBadge active={r.is_active} /> },
    {
      key: "actions",
      header: "Дії",
      render: (r) => (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => openEditUnit(r)}
            className="rounded-lg border border-stone-300 px-2.5 py-1 text-xs font-medium hover:bg-stone-100"
          >
            Редагувати
          </button>
          <button
            type="button"
            onClick={() => void handleDelete(r.id, r.name)}
            className="rounded-lg border border-rose-300 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
          >
            Видалити
          </button>
        </div>
      )
    }
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-stone-900">Керування інвентарем (Менеджер)</h1>
          <p className="mt-1 text-sm text-stone-500">
            Довідники локацій, категорій та будиночків. Гібридне видалення D-012: без залежностей — DELETE, зі звʼязками — «Деактивовано».
          </p>
        </div>

        <button
          type="button"
          onClick={openCreateForm}
          className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800"
        >
          + Додати {tab === "units" ? "юніт" : tab === "locations" ? "локацію" : "категорію"}
        </button>
      </div>

      {/* Вкладки */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-stone-200 pb-3">
        <div className="flex gap-2">
          {(
            [
              ["units", "Юніти (Будиночки)"],
              ["locations", "Локації"],
              ["categories", "Категорії"]
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => handleSwitchTab(key)}
              className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${
                tab === key
                  ? "bg-emerald-700 text-white"
                  : "bg-white text-stone-600 border border-stone-200 hover:bg-stone-100"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-stone-700">
          <input
            type="checkbox"
            checked={includeInactive}
            onChange={(e) => setIncludeInactive(e.target.checked)}
            className="h-4 w-4 rounded border-stone-300 text-emerald-700"
          />
          <span>Показувати деактивовані</span>
        </label>
      </div>

      {/* Фільтри */}
      {tab !== "categories" && (
        <div className="flex flex-wrap items-end gap-3 rounded-2xl border border-stone-200 bg-white p-4">
          <div className="min-w-[200px] flex-1">
            <label className="mb-1 block text-xs font-medium text-stone-600">Пошук</label>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Назва або регіон..."
              className="w-full rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
            />
          </div>
          {tab === "units" && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Локація</label>
                <select
                  value={filterLocationId}
                  onChange={(e) => setFilterLocationId(e.target.value)}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                >
                  <option value="">Усі</option>
                  {allLocations.map((loc) => (
                    <option key={loc.id} value={loc.id}>
                      {loc.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Категорія</label>
                <select
                  value={filterCategoryId}
                  onChange={(e) => setFilterCategoryId(e.target.value)}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                >
                  <option value="">Усі</option>
                  {allCategories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name}
                    </option>
                  ))}
                </select>
              </div>
            </>
          )}
        </div>
      )}

      <Alert error={error} />
      {successMsg && <Alert variant="success" title="Успіх" message={successMsg} />}
      {deleteBanner && (
        <Alert
          variant={deleteBanner.action === "deactivated" ? "warning" : "info"}
          title={
            deleteBanner.action === "deactivated"
              ? `Запис #${deleteBanner.id} деактивовано (D-012)`
              : `Запис #${deleteBanner.id} фізично видалено`
          }
          message={deleteBanner.message}
        />
      )}

      {/* Форма створення/редагування */}
      {formOpen && (
        <form
          onSubmit={handleSave}
          className="space-y-4 rounded-2xl border border-emerald-200 bg-white p-6 shadow-sm"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-stone-900">
              {editingId === null ? "Створення запису" : `Редагування #${editingId}`}
            </h2>
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="text-sm text-stone-500 hover:text-stone-800"
            >
              Закрити ✕
            </button>
          </div>

          {tab === "locations" && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Назва *</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={locName}
                  onChange={(e) => setLocName(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Регіон *</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={locRegion}
                  onChange={(e) => setLocRegion(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium text-stone-600">Адреса *</label>
                <input
                  type="text"
                  required
                  minLength={3}
                  value={locAddress}
                  onChange={(e) => setLocAddress(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium text-stone-600">Опис</label>
                <textarea
                  rows={2}
                  value={locDesc}
                  onChange={(e) => setLocDesc(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <label className="inline-flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={locActive}
                  onChange={(e) => setLocActive(e.target.checked)}
                />
                <span>Активна локація</span>
              </label>
            </div>
          )}

          {tab === "categories" && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Назва *</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={catName}
                  onChange={(e) => setCatName(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Ціна/доба (₴) *</label>
                <input
                  type="number"
                  step="0.01"
                  min="1"
                  required
                  value={catPrice}
                  onChange={(e) => setCatPrice(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Місткість (гостей) *</label>
                <input
                  type="number"
                  min={1}
                  max={50}
                  required
                  value={catCapacity}
                  onChange={(e) => setCatCapacity(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="sm:col-span-3">
                <label className="mb-1 block text-xs font-medium text-stone-600">Опис</label>
                <textarea
                  rows={2}
                  value={catDesc}
                  onChange={(e) => setCatDesc(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <label className="inline-flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={catActive}
                  onChange={(e) => setCatActive(e.target.checked)}
                />
                <span>Активна категорія</span>
              </label>
            </div>
          )}

          {tab === "units" && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Локація *</label>
                <select
                  required
                  value={unitLocationId}
                  onChange={(e) => setUnitLocationId(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                >
                  {allLocations.map((loc) => (
                    <option key={loc.id} value={loc.id}>
                      {loc.name} {!loc.is_active ? "(Деактивовано)" : ""}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Категорія *</label>
                <select
                  required
                  value={unitCategoryId}
                  onChange={(e) => setUnitCategoryId(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                >
                  {allCategories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name} ({cat.base_price_per_night} ₴) {!cat.is_active ? "(Деактивовано)" : ""}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">Назва юніта *</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={unitName}
                  onChange={(e) => setUnitName(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-stone-600">
                  Шлях до фото (/media/...) *
                </label>
                <input
                  type="text"
                  required
                  value={unitImagePath}
                  onChange={(e) => setUnitImagePath(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm font-mono"
                />
                <div className="mt-1.5 flex flex-wrap gap-1">
                  {PRESET_IMAGES.map((img, i) => (
                    <button
                      key={img}
                      type="button"
                      onClick={() => setUnitImagePath(img)}
                      className="rounded border border-stone-200 px-2 py-0.5 text-[11px] hover:bg-stone-100"
                    >
                      unit-{i + 1}
                    </button>
                  ))}
                </div>
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium text-stone-600">Опис</label>
                <textarea
                  rows={2}
                  value={unitDesc}
                  onChange={(e) => setUnitDesc(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <label className="inline-flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={unitActive}
                  onChange={(e) => setUnitActive(e.target.checked)}
                />
                <span>Активний юніт</span>
              </label>
            </div>
          )}

          <div className="flex gap-2 pt-2">
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
            >
              {saving ? "Збереження..." : "Зберегти"}
            </button>
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="rounded-xl border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-100"
            >
              Скасувати
            </button>
          </div>
        </form>
      )}

      {/* Таблиці */}
      {tab === "units" && (
        <DataTable
          columns={unitColumns}
          rows={units}
          rowKey={(r) => r.id}
          loading={loading}
          emptyText="Юнітів за цими фільтрами не знайдено."
          page={page}
          totalPages={totalPages}
          total={total}
          sortBy={sortBy}
          sortOrder={sortOrder}
          onSortChange={handleSort}
          onPageChange={(p) => void loadData(p)}
        />
      )}

      {tab === "locations" && (
        <DataTable
          columns={locationColumns}
          rows={locations}
          rowKey={(r) => r.id}
          loading={loading}
          emptyText="Локацій не знайдено."
          page={page}
          totalPages={totalPages}
          total={total}
          sortBy={sortBy}
          sortOrder={sortOrder}
          onSortChange={handleSort}
          onPageChange={(p) => void loadData(p)}
        />
      )}

      {tab === "categories" && (
        <DataTable
          columns={categoryColumns}
          rows={categories}
          rowKey={(r) => r.id}
          loading={loading}
          emptyText="Категорій не знайдено."
          page={page}
          totalPages={totalPages}
          total={total}
          sortBy={sortBy}
          sortOrder={sortOrder}
          onSortChange={handleSort}
          onPageChange={(p) => void loadData(p)}
        />
      )}
    </div>
  );
}
