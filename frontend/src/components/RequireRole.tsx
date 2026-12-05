import type { ReactNode } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { Alert } from "./Alert";
import { useAuth } from "../context/AuthContext";

interface RequireRoleProps {
  role: string;
  children: ReactNode;
}

export function RequireRole({ role, children }: RequireRoleProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="py-12 text-center text-sm text-stone-500">
        Перевірка прав доступу...
      </div>
    );
  }

  if (!user) {
    const next = encodeURIComponent(`${location.pathname}${location.search}`);
    return <Navigate to={`/login?next=${next}`} replace />;
  }

  if (user.role !== role) {
    return (
      <div className="mx-auto max-w-lg space-y-4 py-8">
        <Alert
          variant="error"
          title="403 · Доступ заборонено"
          message={`Цей розділ доступний лише для ролі '${role}'. Ваш поточний обліковий запис має роль '${user.role}'.`}
        />
        <Link
          to="/"
          className="inline-block rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800"
        >
          Повернутися до каталогу
        </Link>
      </div>
    );
  }

  return <>{children}</>;
}
