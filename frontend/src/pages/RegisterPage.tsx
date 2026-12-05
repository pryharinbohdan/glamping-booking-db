import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import * as authApi from "../api/auth";
import { getSafeNextPath } from "../api/client";
import { Alert } from "../components/Alert";
import { useAuth } from "../context/AuthContext";

export function RegisterPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { setUser } = useAuth();

  const rawNext = searchParams.get("next");
  const safeNext = getSafeNextPath(rawNext);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setValidationError(null);
    setError(null);

    if (password !== confirmPassword) {
      setValidationError("Паролі не збігаються. Перевірте обидва поля.");
      return;
    }

    setSubmitting(true);
    try {
      const user = await authApi.register({
        full_name: fullName,
        email,
        phone: phone.trim() || null,
        password
      });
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
      <h1 className="text-2xl font-bold text-stone-900">Реєстрація клієнта</h1>
      <p className="mt-1 text-sm text-stone-500">
        Створіть обліковий запис для бронювання будиночків.
      </p>

      <div className="mt-4 space-y-3">
        {validationError && (
          <Alert variant="warning" title="Перевірте пароль" message={validationError} />
        )}
        <Alert error={error} />
      </div>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-stone-700">Повне імʼя</label>
          <input
            type="text"
            required
            minLength={2}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Іван Петренко"
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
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
          <label className="mb-1 block text-sm font-medium text-stone-700">
            Телефон <span className="text-stone-400">(необовʼязково)</span>
          </label>
          <input
            type="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+380671234567"
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-stone-700">
            Пароль <span className="text-stone-400">(мін. 8 символів)</span>
          </label>
          <input
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-stone-700">
            Повторіть пароль
          </label>
          <input
            type="password"
            required
            minLength={8}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
        >
          {submitting ? "Реєстрація..." : "Зареєструватися"}
        </button>
      </form>

      <p className="mt-5 text-center text-sm text-stone-600">
        Вже маєте акаунт?{" "}
        <Link
          to={`/login${rawNext ? `?next=${encodeURIComponent(safeNext)}` : ""}`}
          className="font-semibold text-emerald-700 hover:underline"
        >
          Увійти
        </Link>
      </p>
    </div>
  );
}
