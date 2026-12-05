import { apiFetch } from "./client";
import type { MockWebhookResponse, PaymentTransaction } from "../types/api";

export function initiatePayment(bookingId: number): Promise<PaymentTransaction> {
  return apiFetch<PaymentTransaction>(`/bookings/${bookingId}/payments`, {
    method: "POST"
  });
}

export function sendMockWebhook(payload: {
  transaction_ref: string;
  outcome: "success" | "fail";
  failure_reason?: string;
}): Promise<MockWebhookResponse> {
  return apiFetch<MockWebhookResponse>("/payments/mock-webhook", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
