import { apiFetch } from "./client";
import type {
  BookingItem,
  BookingStatus,
  CategoryItem,
  LocationItem,
  PaginatedResponse,
  SortOrder,
  UnitItem
} from "../types/api";

export interface DeleteResult {
  id: number;
  action: "deleted" | "deactivated";
  message: string;
}

export interface BookingUserSummary {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
}

export interface ManagerBookingItem extends BookingItem {
  user: BookingUserSummary;
}

export interface BookingAuditLogItem {
  id: number;
  booking_id: number;
  changed_by_user_id: number | null;
  changed_by_email: string | null;
  old_status: BookingStatus | null;
  new_status: BookingStatus;
  reason: string | null;
  created_at: string;
}

export interface ManagerReportSummary {
  date_from: string | null;
  date_to: string | null;
  total_bookings: number;
  hold_count: number;
  confirmed_count: number;
  cancelled_count: number;
  expired_count: number;
  total_confirmed_revenue: string;
  completed_payments_count: number;
  completed_payments_amount: string;
  failed_payments_count: number;
  pending_payments_count: number;
  active_units_count: number;
}

export interface LocationPayload {
  name: string;
  region: string;
  address: string;
  description: string | null;
  is_active: boolean;
}

export interface CategoryPayload {
  name: string;
  base_price_per_night: string;
  capacity: number;
  description: string | null;
  is_active: boolean;
}

export interface UnitPayload {
  location_id: number;
  category_id: number;
  name: string;
  description: string | null;
  image_path: string;
  is_active: boolean;
}

function buildQuery(params: Record<string, string | number | boolean | undefined>): string {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") {
      qs.set(key, String(value));
    }
  }
  const str = qs.toString();
  return str ? `?${str}` : "";
}

// ---------- LOCATIONS ----------
export function managerListLocations(params: {
  include_inactive: boolean;
  search?: string;
  page: number;
  page_size: number;
  sort_by: string;
  sort_order: SortOrder;
}): Promise<PaginatedResponse<LocationItem>> {
  return apiFetch<PaginatedResponse<LocationItem>>(
    `/manager/locations${buildQuery(params)}`
  );
}

export function managerCreateLocation(payload: LocationPayload): Promise<LocationItem> {
  return apiFetch<LocationItem>("/manager/locations", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function managerUpdateLocation(
  id: number,
  payload: Partial<LocationPayload>
): Promise<LocationItem> {
  return apiFetch<LocationItem>(`/manager/locations/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload)
  });
}

export function managerDeleteLocation(id: number): Promise<DeleteResult> {
  return apiFetch<DeleteResult>(`/manager/locations/${id}`, {
    method: "DELETE"
  });
}

// ---------- CATEGORIES ----------
export function managerListCategories(params: {
  include_inactive: boolean;
  page: number;
  page_size: number;
  sort_by: string;
  sort_order: SortOrder;
}): Promise<PaginatedResponse<CategoryItem>> {
  return apiFetch<PaginatedResponse<CategoryItem>>(
    `/manager/categories${buildQuery(params)}`
  );
}

export function managerCreateCategory(payload: CategoryPayload): Promise<CategoryItem> {
  return apiFetch<CategoryItem>("/manager/categories", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function managerUpdateCategory(
  id: number,
  payload: Partial<CategoryPayload>
): Promise<CategoryItem> {
  return apiFetch<CategoryItem>(`/manager/categories/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload)
  });
}

export function managerDeleteCategory(id: number): Promise<DeleteResult> {
  return apiFetch<DeleteResult>(`/manager/categories/${id}`, {
    method: "DELETE"
  });
}

// ---------- UNITS ----------
export function managerListUnits(params: {
  include_inactive: boolean;
  location_id?: number;
  category_id?: number;
  search?: string;
  page: number;
  page_size: number;
  sort_by: string;
  sort_order: SortOrder;
}): Promise<PaginatedResponse<UnitItem>> {
  return apiFetch<PaginatedResponse<UnitItem>>(
    `/manager/units${buildQuery(params)}`
  );
}

export function managerCreateUnit(payload: UnitPayload): Promise<UnitItem> {
  return apiFetch<UnitItem>("/manager/units", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function managerUpdateUnit(
  id: number,
  payload: Partial<UnitPayload>
): Promise<UnitItem> {
  return apiFetch<UnitItem>(`/manager/units/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload)
  });
}

export function managerDeleteUnit(id: number): Promise<DeleteResult> {
  return apiFetch<DeleteResult>(`/manager/units/${id}`, {
    method: "DELETE"
  });
}

// ---------- BOOKINGS, AUDIT, REPORTS ----------
export function managerListBookings(params: {
  status?: BookingStatus | "";
  unit_id?: number;
  user_id?: number;
  date_from?: string;
  date_to?: string;
  page: number;
  page_size: number;
  sort_by: string;
  sort_order: SortOrder;
}): Promise<PaginatedResponse<ManagerBookingItem>> {
  return apiFetch<PaginatedResponse<ManagerBookingItem>>(
    `/manager/bookings${buildQuery(params)}`
  );
}

export function managerCancelBooking(
  bookingId: number,
  reason?: string
): Promise<ManagerBookingItem> {
  return apiFetch<ManagerBookingItem>(`/manager/bookings/${bookingId}/cancel`, {
    method: "POST",
    body: JSON.stringify(reason ? { reason } : {})
  });
}

export function managerListAuditLogs(params: {
  booking_id?: number;
  new_status?: BookingStatus | "";
  page: number;
  page_size: number;
  sort_by: string;
  sort_order: SortOrder;
}): Promise<PaginatedResponse<BookingAuditLogItem>> {
  return apiFetch<PaginatedResponse<BookingAuditLogItem>>(
    `/manager/audit-logs${buildQuery(params)}`
  );
}

export function managerReportSummary(params: {
  date_from?: string;
  date_to?: string;
}): Promise<ManagerReportSummary> {
  return apiFetch<ManagerReportSummary>(`/manager/reports/summary${buildQuery(params)}`);
}
