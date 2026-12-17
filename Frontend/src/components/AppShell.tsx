import { useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Bell,
  Calendar,
  CalendarCog,
  ClipboardList,
  LogOut,
  Menu,
  Radio,
  ShieldCheck,
  Tag,
  Ticket,
  UserCircle,
  Users,
  X,
} from "lucide-react";
import { hasAnyRole, hasPermission } from "../auth/permissions";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { RoleBadge } from "./StatusBadge";

interface NavItem {
  to: string;
  label: string;
  icon: typeof Calendar;
  badge?: number;
}

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const { unreadCount, notificationsStatus } = useRealtime();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  if (!user) return null;

  const primaryLinks: NavItem[] = [
    { to: "/events", label: "Discover Events", icon: Calendar },
    { to: "/bookings", label: "My Bookings", icon: Ticket },
    {
      to: "/notifications",
      label: "Notifications",
      icon: Bell,
      badge: unreadCount,
    },
    { to: "/profile", label: "Profile & Security", icon: UserCircle },
  ];

  const organizerLinks: NavItem[] =
    hasPermission(user.role, "events:create") ||
    hasPermission(user.role, "events:edit_own") ||
    hasPermission(user.role, "events:edit_any")
      ? [{ to: "/manage/events", label: "Manage Events", icon: CalendarCog }]
      : [];

  const adminLinks: NavItem[] = hasAnyRole(user.role, ["admin"])
    ? [
        { to: "/admin/users", label: "Users & Roles", icon: Users },
        { to: "/admin/categories", label: "Categories", icon: Tag },
        { to: "/admin/audit-logs", label: "Audit Logs", icon: ClipboardList },
      ]
    : [];

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const renderLink = (item: NavItem) => {
    const Icon = item.icon;
    return (
      <NavLink
        key={item.to}
        to={item.to}
        onClick={() => setMobileMenuOpen(false)}
        className={({ isActive }) =>
          `flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium transition ${
            isActive
              ? "bg-stone-900 text-white shadow-xs"
              : "text-stone-600 hover:bg-stone-100 hover:text-stone-900"
          }`
        }
      >
        <span className="flex items-center gap-2.5">
          <Icon className="h-4 w-4 shrink-0" />
          <span>{item.label}</span>
        </span>
        {typeof item.badge === "number" && item.badge > 0 && (
          <span className="rounded-full bg-indigo-600 px-2 py-0.5 text-[11px] font-semibold text-white">
            {item.badge > 99 ? "99+" : item.badge}
          </span>
        )}
      </NavLink>
    );
  };

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between">
      <div className="space-y-6">
        <div className="flex items-center justify-between px-1">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-stone-900 text-white">
              <Ticket className="h-4 w-4" />
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight text-stone-900">
                EventDesk
              </p>
              <p className="text-[11px] text-stone-500">Operations Console</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="space-y-5">
          <div>
            <p className="mb-1.5 px-3 text-[11px] font-semibold tracking-wider text-stone-400 uppercase">
              Workspace
            </p>
            <div className="space-y-1">{primaryLinks.map(renderLink)}</div>
          </div>

          {organizerLinks.length > 0 && (
            <div>
              <p className="mb-1.5 px-3 text-[11px] font-semibold tracking-wider text-stone-400 uppercase">
                Organizer Studio
              </p>
              <div className="space-y-1">{organizerLinks.map(renderLink)}</div>
            </div>
          )}

          {adminLinks.length > 0 && (
            <div>
              <p className="mb-1.5 flex items-center gap-1 px-3 text-[11px] font-semibold tracking-wider text-stone-400 uppercase">
                <ShieldCheck className="h-3.5 w-3.5" />
                Administration
              </p>
              <div className="space-y-1">{adminLinks.map(renderLink)}</div>
            </div>
          )}
        </nav>
      </div>

      <div className="space-y-3 border-t border-stone-200 pt-4">
        <div className="flex items-center justify-between rounded-lg bg-stone-50 px-3 py-2 text-xs">
          <span className="flex items-center gap-1.5 text-stone-600">
            <Radio
              className={`h-3.5 w-3.5 ${
                notificationsStatus === "connected"
                  ? "text-emerald-600"
                  : notificationsStatus === "connecting"
                    ? "text-amber-500"
                    : "text-stone-400"
              }`}
            />
            Live feed
          </span>
          <span className="font-medium text-stone-700 capitalize">
            {notificationsStatus}
          </span>
        </div>

        <div className="rounded-xl border border-stone-200 bg-white p-3">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-stone-900">
                {user.full_name}
              </p>
              <p className="truncate text-xs text-stone-500">{user.email}</p>
            </div>
            <RoleBadge role={user.role} />
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-lg border border-stone-200 px-3 py-1.5 text-xs font-medium text-stone-700 transition hover:bg-stone-50 hover:text-stone-900"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#faf9f6] lg:grid lg:grid-cols-[260px_1fr]">
      <aside className="hidden border-r border-stone-200 bg-white px-4 py-5 lg:sticky lg:top-0 lg:block lg:h-screen">
        {sidebarContent}
      </aside>

      {mobileMenuOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-stone-900/40"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative z-10 w-72 bg-white px-4 py-5 shadow-xl">
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-stone-200 bg-white/90 px-4 py-3 backdrop-blur lg:hidden">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-stone-200 px-2.5 py-1.5 text-sm font-medium text-stone-700"
          >
            <Menu className="h-4 w-4" />
            Menu
          </button>
          <span className="text-sm font-bold text-stone-900">EventDesk</span>
          <RoleBadge role={user.role} />
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}
