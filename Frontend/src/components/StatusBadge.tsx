import type { EventStatus, NotificationType, UserRole } from "../types/api";

const EVENT_STATUS_STYLES: Record<EventStatus, string> = {
  draft: "bg-stone-100 text-stone-700 border-stone-200",
  published: "bg-emerald-50 text-emerald-700 border-emerald-200",
  cancelled: "bg-rose-50 text-rose-700 border-rose-200",
  completed: "bg-indigo-50 text-indigo-700 border-indigo-200",
};

const ROLE_STYLES: Record<UserRole, string> = {
  admin: "bg-amber-50 text-amber-800 border-amber-200",
  organizer: "bg-teal-50 text-teal-800 border-teal-200",
  attendee: "bg-stone-100 text-stone-700 border-stone-200",
};

const NOTIFICATION_STYLES: Record<NotificationType, string> = {
  booking: "bg-sky-50 text-sky-700 border-sky-200",
  event: "bg-violet-50 text-violet-700 border-violet-200",
  review: "bg-amber-50 text-amber-700 border-amber-200",
};

export function EventStatusBadge({ status }: { status: EventStatus }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${EVENT_STATUS_STYLES[status]}`}
    >
      {status}
    </span>
  );
}

export function RoleBadge({ role }: { role: UserRole }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${ROLE_STYLES[role]}`}
    >
      {role}
    </span>
  );
}

export function NotificationTypeBadge({ type }: { type: NotificationType }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${NOTIFICATION_STYLES[type]}`}
    >
      {type}
    </span>
  );
}
