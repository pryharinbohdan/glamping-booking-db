import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function Navbar() {
  const { user, loading, authUnavailable, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = async () => {
    await signOut();
    navigate("/");
  };

  const currentNext = encodeURIComponent(`${location.pathname}${location.search}`);

  return (
    <header className="border-b border-stone-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3.5">
        <div className="flex flex-wrap items-center gap-6">
          <Link to="/" className="flex items-center gap-2 text-lg font-bold text-emerald-900">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-700 text-sm text-white">
              GB
            </span>
            <span>Glamping Booking</span>
          </Link>
          <nav className="flex flex-wrap items-center gap-4 text-sm font-medium text-stone-600">
            <Link to="/" className="hover:text-emerald-800">
              Каталог
            </Link>
            {user && (
              <Link to="/bookings/my" className="hover:text-emerald-800">
                Мої бронювання
              </Link>
            )}
            {user?.role === "manager" && (
              <>
                <Link
                  to="/manager/inventory"
                  className="rounded-lg bg-emerald-50 px-2.5 py-1 text-emerald-800 hover:bg-emerald-100"
                >
                  Інвентар
                </Link>
                <Link
                  to="/manager/bookings"
                  className="rounded-lg bg-emerald-50 px-2.5 py-1 text-emerald-800 hover:bg-emerald-100"
                >
                  Броні та звіти
                </Link>
              </>
            )}
          </nav>
        </div>

        <div className="flex items-center gap-3 text-sm">
          {loading ? (
            <span className="text-stone-400">Перевірка сесії...</span>
          ) : user ? (
            <>
              <span className="hidden text-stone-600 sm:inline">
                {user.full_name}{" "}
                <span className="rounded bg-stone-100 px-1.5 py-0.5 text-xs text-stone-500">
                  {user.role}
                </span>
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-lg border border-stone-300 px-3 py-1.5 font-medium text-stone-700 hover:bg-stone-100"
              >
                Вийти
              </button>
            </>
          ) : (
            <>
              <Link
                to={`/login?next=${currentNext}`}
                className="rounded-lg border border-stone-300 px-3 py-1.5 font-medium text-stone-700 hover:bg-stone-100"
              >
                Увійти
              </Link>
              <Link
                to={`/register?next=${currentNext}`}
                className="rounded-lg bg-emerald-700 px-3 py-1.5 font-medium text-white hover:bg-emerald-800"
              >
                Реєстрація
              </Link>
            </>
          )}
        </div>
      </div>

      {authUnavailable && (
        <div className="border-t border-amber-200 bg-amber-50 px-4 py-2 text-center text-xs text-amber-900">
          Сервіс сесій тимчасово недоступний (503). Каталог працює напряму з PostgreSQL; вхід і бронювання відновляться після запуску Redis.
        </div>
      )}
    </header>
  );
}
