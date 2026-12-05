import { apiFetch } from "./client";
import type {
  CategoryItem,
  LocationItem,
  PaginatedResponse,
  SortOrder,
  UnitItem
} from "../types/api";

export interface UnitsFilterParams {
  location_id?: number;
  category_id?: number;
  guests?: number;
  min_price?: string;
  max_price?: string;
  search?: string;
  check_in_date?: string;
  check_out_date?: string;
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: SortOrder;
}

function buildQuery(params: Record<string, string | number | undefined>): string {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") {
      qs.set(key, String(value));
    }
  }
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

export function listLocations(): Promise<PaginatedResponse<LocationItem>> {
  return apiFetch<PaginatedResponse<LocationItem>>("/locations?page=1&page_size=100");
}

export function listCategories(): Promise<PaginatedResponse<CategoryItem>> {
  return apiFetch<PaginatedResponse<CategoryItem>>("/categories?page=1&page_size=100");
}

export function listUnits(params: UnitsFilterParams): Promise<PaginatedResponse<UnitItem>> {
  const query = buildQuery({
    location_id: params.location_id,
    category_id: params.category_id,
    guests: params.guests,
    min_price: params.min_price,
    max_price: params.max_price,
    search: params.search,
    check_in_date: params.check_in_date,
    check_out_date: params.check_out_date,
    page: params.page ?? 1,
    page_size: params.page_size ?? 12,
    sort_by: params.sort_by ?? "id",
    sort_order: params.sort_order ?? "asc"
  });
  return apiFetch<PaginatedResponse<UnitItem>>(`/units${query}`);
}

export function getUnit(
  unitId: number,
  dates?: { check_in_date?: string; check_out_date?: string }
): Promise<UnitItem> {
  const query = buildQuery({
    check_in_date: dates?.check_in_date,
    check_out_date: dates?.check_out_date
  });
  return apiFetch<UnitItem>(`/units/${unitId}${query}`);
}
