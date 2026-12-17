import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { hasAnyRole, hasPermission, type Permission } from "../auth/permissions";
import { useAuth } from "../context/AuthContext";
import type { UserRole } from "../types/api";

interface ProtectedRouteProps {
  children: ReactNode;
  roles?: readonly UserRole[];
  permission?: Permission;
}

export function ProtectedRoute({
  children,
  roles,
  permission,
}: ProtectedRouteProps) {
  const { user, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#faf9f6]">
        <div className="rounded-xl border border-stone-200 bg-white px-5 py-3 text-sm font-medium text-stone-600 shadow-xs">
          Loading workspace…
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (roles && !hasAnyRole(user.role, roles)) {
    return <Navigate to="/events" replace />;
  }

  if (permission && !hasPermission(user.role, permission)) {
    return <Navigate to="/events" replace />;
  }

  return <>{children}</>;
}
