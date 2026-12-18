from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    ORGANIZER = "organizer"
    ATTENDEE = "attendee"


ROLE_PERMISSION_KEYS = {
    UserRole.ADMIN: frozenset(
        {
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
        }
    ),
    UserRole.ORGANIZER: frozenset(
        {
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
        }
    ),
    UserRole.ATTENDEE: frozenset(
        {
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
        }
    ),
}

PERMISSION_DESCRIPTIONS = {
    "auth:register": "Register a non-admin account",
    "profile:read_own": "View own profile",
    "profile:update_own": "Update own profile",
    "password:update_own": "Change own password",
    "users:read": "View all user accounts",
    "users:role:update": "Change another user's role",
    "users:status:update": "Activate/deactivate, soft-delete, and restore user accounts",
    "events:create": "Create an event",
    "events:edit_own": "Edit an event owned by the organizer",
    "events:cancel_own": "Cancel an event owned by the organizer",
    "events:edit_any": "Edit any event",
    "events:cancel_any": "Cancel any event",
    "events:view_published": "View published events",
    "bookings:create": "Book tickets for an event",
    "bookings:cancel_own": "Cancel own booking",
    "bookings:cancel_any": "Cancel any booking",
    "reviews:create_if_booked": "Review an event the user booked",
    "reviews:reply_on_own_event": "Reply to reviews on own events",
    "reviews:reply_any": "Reply to any review",
    "reviews:manage_own": "Edit or delete own reviews",
    "reviews:manage_any": "Edit or delete any review",
    "notifications:view_own": "View own notifications",
    "audit_logs:view": "View audit logs",
}
