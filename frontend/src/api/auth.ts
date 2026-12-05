import { apiFetch } from "./client";
import type { User } from "../types/api";

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
  phone?: string | null;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export function getMe(): Promise<User> {
  return apiFetch<User>("/auth/me");
}

export function login(payload: LoginPayload): Promise<User> {
  return apiFetch<User>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function register(payload: RegisterPayload): Promise<User> {
  return apiFetch<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function logout(): Promise<{ message: string }> {
  return apiFetch<{ message: string }>("/auth/logout", {
    method: "POST"
  });
}
