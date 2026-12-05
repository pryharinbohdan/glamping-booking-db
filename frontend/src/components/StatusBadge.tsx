import type { BookingStatus, PaymentStatus } from "../types/api";

const STATUS_MAP: Record<
  BookingStatus | PaymentStatus,
  { label: string; classes: string }
> = {
  hold: { label: "Утримання (hold)", classes: "bg-amber-100 text-amber-800 border-amber-200" },
  confirmed: { label: "Підтверджено", classes: "bg-emerald-100 text-emerald-800 border-emerald-200" },
  expired: { label: "Прострочено", classes: "bg-stone-200 text-stone-700 border-stone-300" },
  cancelled: { label: "Скасовано", classes: "bg-rose-100 text-rose-800 border-rose-200" },
  pending: { label: "Очікує оплати", classes: "bg-sky-100 text-sky-800 border-sky-200" },
  completed: { label: "Оплачено", classes: "bg-emerald-100 text-emerald-800 border-emerald-200" },
  failed: { label: "Відхилено", classes: "bg-rose-100 text-rose-800 border-rose-200" }
};

export function StatusBadge({ status }: { status: BookingStatus | PaymentStatus }) {
  const meta = STATUS_MAP[status] ?? {
    label: status,
    classes: "bg-stone-100 text-stone-700 border-stone-200"
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${meta.classes}`}
    >
      {meta.label}
    </span>
  );
}
