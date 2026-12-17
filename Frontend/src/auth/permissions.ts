import type { UserRole } from "../types/api";

export type Permission =
  | "auth:register"
  | "profile:read_own"
  | "profile:update_own"
  | "password:update_own"
  | "users:read"
  | "users:role:update"
  | "users:status:update"
  | "events:create"
  | "events:edit_own"
  | "events:cancel_own"
  | "events:edit_any"
  | "events:cancel_any"
  | "events:view_published"
  | "bookings:create"
  | "bookings:cancel_own"
  | "bookings:cancel_any"
  | "reviews:create_if_booked"
  | "reviews:reply_on_own_event"
  | "reviews:reply_any"
  | "reviews:manage_own"
  | "reviews:manage_any"
  | "notifications:view_own"
  | "audit_logs:view";

const ROLE_PERMISSION_KEYS: Record<UserRole, ReadonlySet<Permission>> = {
  admin: new Set<Permission>([
    "profile:read_own",
    "profile:update_own",
    "password:update_own",
    "users:read",
    "users:role:update",
    "users:status:update",
    "events:create",
    "events:edit_any",
    "events:cancel_any",
    "events:view_published",
    "bookings:create",
    "bookings:cancel_any",
    "reviews:create_if_booked",
    "reviews:reply_any",
    "reviews:manage_own",
    "reviews:manage_any",
    "notifications:view_own",
    "audit_logs:view",
  ]),
  organizer: new Set<Permission>([
    "auth:register",
    "profile:read_own",
    "profile:update_own",
    "password:update_own",
    "events:create",
    "events:edit_own",
    "events:cancel_own",
    "events:view_published",
    "bookings:create",
    "bookings:cancel_own",
    "reviews:create_if_booked",
    "reviews:reply_on_own_event",
    "reviews:manage_own",
    "notifications:view_own",
  ]),
  attendee: new Set<Permission>([
    "auth:register",
    "profile:read_own",
    "profile:update_own",
    "password:update_own",
    "events:view_published",
    "bookings:create",
    "bookings:cancel_own",
    "reviews:create_if_booked",
    "reviews:manage_own",
    "notifications:view_own",
  ]),
};

export function hasPermission(
  role: UserRole | undefined | null,
  permission: Permission,
): boolean {
  if (!role) return false;
  return ROLE_PERMISSION_KEYS[role].has(permission);
}

export function hasAnyRole(
  role: UserRole | undefined | null,
  allowed: readonly UserRole[],
): boolean {
  if (!role) return false;
  return allowed.includes(role);
}
