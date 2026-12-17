import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { ToastContainer } from "./components/ToastContainer";
import { AuthProvider } from "./context/AuthContext";
import { RealtimeProvider } from "./context/RealtimeContext";
import { ToastProvider } from "./context/ToastContext";
import { AdminAuditLogsPage } from "./pages/AdminAuditLogsPage";
import { AdminCategoriesPage } from "./pages/AdminCategoriesPage";
import { AdminUsersPage } from "./pages/AdminUsersPage";
import { AuthPage } from "./pages/AuthPage";
import { BookingsPage } from "./pages/BookingsPage";
import { EventDetailPage } from "./pages/EventDetailPage";
import { EventsPage } from "./pages/EventsPage";
import { ManageEventsPage } from "./pages/ManageEventsPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { ProfilePage } from "./pages/ProfilePage";

function ProtectedLayout({ children }: { children: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <AppShell>{children}</AppShell>
    </ProtectedRoute>
  );
}

export function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <RealtimeProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<AuthPage initialMode="login" />} />
              <Route
                path="/register"
                element={<AuthPage initialMode="register" />}
              />

              <Route
                path="/events"
                element={
                  <ProtectedLayout>
                    <EventsPage />
                  </ProtectedLayout>
                }
              />
              <Route
                path="/events/:eventId"
                element={
                  <ProtectedLayout>
                    <EventDetailPage />
                  </ProtectedLayout>
                }
              />
              <Route
                path="/bookings"
                element={
                  <ProtectedLayout>
                    <BookingsPage />
                  </ProtectedLayout>
                }
              />
              <Route
                path="/notifications"
                element={
                  <ProtectedLayout>
                    <NotificationsPage />
                  </ProtectedLayout>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedLayout>
                    <ProfilePage />
                  </ProtectedLayout>
                }
              />

              <Route
                path="/manage/events"
                element={
                  <ProtectedRoute roles={["admin", "organizer"]}>
                    <AppShell>
                      <ManageEventsPage />
                    </AppShell>
                  </ProtectedRoute>
                }
              />

              <Route
                path="/admin/users"
                element={
                  <ProtectedRoute roles={["admin"]}>
                    <AppShell>
                      <AdminUsersPage />
                    </AppShell>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/categories"
                element={
                  <ProtectedRoute roles={["admin"]}>
                    <AppShell>
                      <AdminCategoriesPage />
                    </AppShell>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/audit-logs"
                element={
                  <ProtectedRoute roles={["admin"]}>
                    <AppShell>
                      <AdminAuditLogsPage />
                    </AppShell>
                  </ProtectedRoute>
                }
              />

              <Route path="*" element={<Navigate to="/events" replace />} />
            </Routes>
          </BrowserRouter>
          <ToastContainer />
        </RealtimeProvider>
      </AuthProvider>
    </ToastProvider>
  );
}

export default App;
