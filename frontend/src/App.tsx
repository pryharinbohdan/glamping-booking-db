import { Navigate, Route, Routes } from "react-router-dom";
import { Navbar } from "./components/Navbar";
import { RequireAuth } from "./components/RequireAuth";
import { RequireRole } from "./components/RequireRole";
import { AuthProvider } from "./context/AuthContext";
import { BookingCheckoutPage } from "./pages/BookingCheckoutPage";
import { CatalogPage } from "./pages/CatalogPage";
import { LoginPage } from "./pages/LoginPage";
import { MockBankPage } from "./pages/MockBankPage";
import { MyBookingsPage } from "./pages/MyBookingsPage";
import { RegisterPage } from "./pages/RegisterPage";
import { UnitDetailPage } from "./pages/UnitDetailPage";
import { ManagerBookingsPage } from "./pages/manager/ManagerBookingsPage";
import { ManagerInventoryPage } from "./pages/manager/ManagerInventoryPage";

export function App() {
  return (
    <AuthProvider>
      <div className="min-h-screen bg-stone-50 text-stone-900">
        <Navbar />
        <main className="mx-auto max-w-6xl px-4 py-8">
          <Routes>
            <Route path="/" element={<CatalogPage />} />
            <Route path="/units/:unitId" element={<UnitDetailPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route
              path="/bookings/my"
              element={
                <RequireAuth>
                  <MyBookingsPage />
                </RequireAuth>
              }
            />
            <Route
              path="/bookings/:bookingId/checkout"
              element={
                <RequireAuth>
                  <BookingCheckoutPage />
                </RequireAuth>
              }
            />
            <Route
              path="/payments/mock/:transactionRef"
              element={
                <RequireAuth>
                  <MockBankPage />
                </RequireAuth>
              }
            />
            <Route
              path="/manager/inventory"
              element={
                <RequireRole role="manager">
                  <ManagerInventoryPage />
                </RequireRole>
              }
            />
            <Route
              path="/manager/bookings"
              element={
                <RequireRole role="manager">
                  <ManagerBookingsPage />
                </RequireRole>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </AuthProvider>
  );
}

export default App;
