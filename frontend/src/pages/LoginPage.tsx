import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import * as authApi from "../api/auth";
import { getSafeNextPath } from "../api/client";
import { Alert } from "../components/Alert";
import { useAuth } from "../context/AuthContext";

export function LoginPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { setUser } = useAuth();

  const rawNext = searchParams.get("next");
  const safeNext = getSafeNextPath(rawNext);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const user = await authApi.login({ email, password });
      setUser(user);
      navigate(safeNext, { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-md rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
      <h1 className="text-2xl font-bold text-stone-900">Вхід у систему</h1>
      <p className="mt-1 text-sm text-stone-500">
        Увійдіть, щоб оформлювати бронювання та керувати своїми замовленнями.
      </p>

      <div className="mt-4">
        <Alert error={error} />
      </div>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-stone-700">Email</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="client@example.com"
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-stone-700">Пароль</label>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
        >
          {submitting ? "Вхід..." : "Увійти"}
        </button>
      </form>

      <p className="mt-5 text-center text-sm text-stone-600">
        Ще немає акаунту?{" "}
        <Link
          to={`/register${rawNext ? `?next=${encodeURIComponent(safeNext)}` : ""}`}
          className="font-semibold text-emerald-700 hover:underline"
        >
          Зареєструватися
        </Link>
      </p>
    </div>
  );
}
