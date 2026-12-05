export type SortOrder = "asc" | "desc";
export type BookingStatus = "hold" | "confirmed" | "expired" | "cancelled";
export type PaymentStatus = "pending" | "completed" | "failed";

export interface ValidationErrorItem {
  field?: string;
  message: string;
  type?: string;
}

export interface ProblemDetails {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  instance?: string;
  code?: string;
  errors?: ValidationErrorItem[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role: "client" | "manager" | string;
  is_active: boolean;
  created_at: string;
}

export interface LocationItem {
  id: number;
  name: string;
  region: string;
  address: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
}

export interface CategoryItem {
  id: number;
  name: string;
  base_price_per_night: string;
  capacity: number;
  description: string | null;
  is_active: boolean;
  created_at: string;
}

export interface UnitItem {
  id: number;
  location_id: number;
  category_id: number;
  name: string;
  description: string | null;
  image_path: string;
  is_active: boolean;
  created_at: string;
  location: LocationItem;
  category: CategoryItem;
  check_in_date: string | null;
  check_out_date: string | null;
  nights: number | null;
  estimated_total: string | null;
  is_available: boolean | null;
}

export interface BookingItem {
  id: number;
  unit_id: number;
  user_id: number;
  check_in_date: string;
  check_out_date: string;
  nights: number;
  status: BookingStatus;
  expires_at: string | null;
  remaining_seconds: number;
  total_amount: string;
  created_at: string;
  unit: UnitItem;
}

export interface PaymentTransaction {
  id: number;
  booking_id: number;
  transaction_ref: string;
  amount: string;
  status: PaymentStatus;
  provider: string;
  failure_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface MockWebhookResponse {
  transaction: PaymentTransaction;
  booking_status: BookingStatus;
}
