import { formatApiError } from "../api/client";

interface AlertProps {
  error?: unknown;
  title?: string;
  message?: string;
  variant?: "error" | "warning" | "success" | "info";
}

const VARIANT_CLASSES: Record<NonNullable<AlertProps["variant"]>, string> = {
  error: "border-red-200 bg-red-50 text-red-900",
  warning: "border-amber-200 bg-amber-50 text-amber-900",
  success: "border-emerald-200 bg-emerald-50 text-emerald-900",
  info: "border-sky-200 bg-sky-50 text-sky-900"
};

export function Alert({ error, title, message, variant = "error" }: AlertProps) {
  if (!error && !message) {
    return null;
  }

  const parsed = error ? formatApiError(error) : null;
  const heading = title ?? parsed?.title ?? "Повідомлення";
  const body = message ?? parsed?.detail ?? "";
  const code = parsed?.code;
  const items = parsed?.errors ?? [];

  return (
    <div className={`rounded-xl border p-4 text-sm ${VARIANT_CLASSES[variant]}`} role="alert">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold">{heading}</p>
        {code && (
          <span className="rounded bg-white/70 px-2 py-0.5 font-mono text-xs opacity-80">
            {code}
          </span>
        )}
      </div>
      <p className="mt-1">{body}</p>
      {items.length > 0 && (
        <ul className="mt-2 list-disc space-y-0.5 pl-5 text-xs">
          {items.map((item, idx) => (
            <li key={`${item.field ?? "err"}-${idx}`}>
              {item.field ? <span className="font-mono">{item.field}: </span> : null}
              {item.message}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
