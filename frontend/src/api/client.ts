import type { ProblemDetails, ValidationErrorItem } from "../types/api";

export class ApiError extends Error {
  status: number;
  code: string;
  title: string;
  detail: string;
  errors: ValidationErrorItem[];
  retryAfter: number | null;

  constructor(params: {
    status: number;
    code: string;
    title: string;
    detail: string;
    errors?: ValidationErrorItem[];
    retryAfter?: number | null;
  }) {
    super(params.detail);
    this.name = "ApiError";
    this.status = params.status;
    this.code = params.code;
    this.title = params.title;
    this.detail = params.detail;
    this.errors = params.errors ?? [];
    this.retryAfter = params.retryAfter ?? null;
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`/api/v1${path}`, {
    ...init,
    headers,
    credentials: "include"
  });

  if (!response.ok) {
    let problem: ProblemDetails | null = null;
    try {
      problem = (await response.json()) as ProblemDetails;
    } catch {
      problem = null;
    }

    const retryHeader = response.headers.get("Retry-After");
    const retryAfter = retryHeader ? Number.parseInt(retryHeader, 10) : null;

    throw new ApiError({
      status: problem?.status ?? response.status,
      code: problem?.code ?? `HTTP_${response.status}`,
      title: problem?.title ?? "Помилка запиту",
      detail: problem?.detail ?? `Сервер повернув помилку (${response.status}).`,
      errors: problem?.errors ?? [],
      retryAfter: Number.isFinite(retryAfter) ? retryAfter : null
    });
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function getSafeNextPath(rawNext: string | null): string {
  if (!rawNext) {
    return "/";
  }
  const trimmed = rawNext.trim();
  // Дозволяємо виключно локальний відносний шлях, який починається з одного '/'.
  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.startsWith("/\\")) {
    return "/";
  }
  return trimmed;
}

export function formatApiError(err: unknown): {
  title: string;
  detail: string;
  code: string | null;
  errors: ValidationErrorItem[];
} {
  if (err instanceof ApiError) {
    const extraRetry =
      err.status === 429 && err.retryAfter
        ? ` Повторіть спробу через ${err.retryAfter} сек.`
        : "";
    return {
      title: err.title,
      detail: `${err.detail}${extraRetry}`,
      code: err.code,
      errors: err.errors
    };
  }
  if (err instanceof Error) {
    return {
      title: "Помилка зʼєднання",
      detail: err.message,
      code: null,
      errors: []
    };
  }
  return {
    title: "Невідома помилка",
    detail: "Спробуйте повторити дію пізніше.",
    code: null,
    errors: []
  };
}
