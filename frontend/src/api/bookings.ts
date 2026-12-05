import { apiFetch } from "./client";
import type {
  BookingItem,
  BookingStatus,
  PaginatedResponse,
  SortOrder
} from "../types/api";

export interface CreateBookingPayload {
  unit_id: number;
  check_in_date: string;
  check_out_date: string;
  extra_service_ids: number[];
}

export function createBooking(payload: CreateBookingPayload): Promise<BookingItem> {
  return apiFetch<BookingItem>("/bookings", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function listMyBookings(params: {
  status?: BookingStatus | "";
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: SortOrder;
}): Promise<PaginatedResponse<BookingItem>> {
  const qs = new URLSearchParams();
  if (params.status) qs.set("status", params.status);
  qs.set("page", String(params.page ?? 1));
  qs.set("page_size", String(params.page_size ?? 10));
  qs.set("sort_by", params.sort_by ?? "created_at");
  qs.set("sort_order", params.sort_order ?? "desc");
  return apiFetch<PaginatedResponse<BookingItem>>(`/bookings/my?${qs.toString()}`);
}

export function getBooking(bookingId: number): Promise<BookingItem> {
  return apiFetch<BookingItem>(`/bookings/${bookingId}`);
}

export function cancelBooking(bookingId: number, reason?: string): Promise<BookingItem> {
  return apiFetch<BookingItem>(`/bookings/${bookingId}/cancel`, {
    method: "POST",
    body: JSON.stringify(reason ? { reason } : {})
  });
}
