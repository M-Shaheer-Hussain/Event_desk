import { useCallback, useEffect, useState } from "react";
import { Bell, Check, MailOpen, Radio } from "lucide-react";
import { ApiError } from "../api/client";
import { notificationApi } from "../api/services";
import { Pagination } from "../components/Pagination";
import { NotificationTypeBadge } from "../components/StatusBadge";
import { useRealtime } from "../context/RealtimeContext";
import { useToast } from "../context/ToastContext";
import type { NotificationResponse, NotificationType } from "../types/api";
import { formatDateTime } from "../utils/format";

export function NotificationsPage() {
  const { pushToast } = useToast();
  const { notificationsStatus, notificationTick, refreshUnreadCount } =
    useRealtime();

  const [items, setItems] = useState<NotificationResponse[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);

  const [typeFilter, setTypeFilter] = useState<NotificationType | "">("");
  const [readFilter, setReadFilter] = useState<"all" | "unread" | "read">("all");

  const loadNotifications = useCallback(
    async (targetPage = page) => {
      setLoading(true);
      try {
        const res = await notificationApi.listMine({
          page: targetPage,
          page_size: 15,
          notification_type: typeFilter || undefined,
          is_read:
            readFilter === "all"
              ? undefined
              : readFilter === "read"
                ? true
                : false,
        });
        setItems(res.items);
        setPage(res.page);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } catch (err) {
        pushToast({
          title: "Could not load notifications",
          description: err instanceof ApiError ? err.message : undefined,
          tone: "error",
        });
      } finally {
        setLoading(false);
      }
    },
    [page, typeFilter, readFilter, pushToast],
  );

  useEffect(() => {
    void loadNotifications(1);
  }, [typeFilter, readFilter]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (notificationTick > 0) {
      void loadNotifications(1);
    }
  }, [notificationTick]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleToggleRead = async (notif: NotificationResponse) => {
    try {
      const updated = await notificationApi.setReadStatus(
        notif.id,
        !notif.is_read,
      );
      setItems((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      );
      await refreshUnreadCount();
    } catch (err) {
      pushToast({
        title: "Could not update notification",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-stone-900">
            Notifications
          </h1>
          <p className="mt-1 text-sm text-stone-500">
            Booking confirmations, event updates, reminders, and review replies.
          </p>
        </div>

        <div className="inline-flex items-center gap-2 rounded-full border border-stone-200 bg-white px-3 py-1.5 text-xs font-medium text-stone-700">
          <Radio
            className={`h-3.5 w-3.5 ${
              notificationsStatus === "connected"
                ? "text-emerald-600"
                : notificationsStatus === "connecting"
                  ? "text-amber-500"
                  : "text-stone-400"
            }`}
          />
          WebSocket: <span className="capitalize">{notificationsStatus}</span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-stone-200 bg-white p-4">
        <div>
          <label className="block text-[11px] font-semibold text-stone-500">
            Type
          </label>
          <select
            value={typeFilter}
            onChange={(e) =>
              setTypeFilter(e.target.value as NotificationType | "")
            }
            className="mt-1 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All types</option>
            <option value="booking">Booking</option>
            <option value="event">Event</option>
            <option value="review">Review</option>
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-semibold text-stone-500">
            Status
          </label>
          <select
            value={readFilter}
            onChange={(e) =>
              setReadFilter(e.target.value as "all" | "unread" | "read")
            }
            className="mt-1 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="all">All</option>
            <option value="unread">Unread only</option>
            <option value="read">Read only</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="rounded-2xl border border-stone-200 bg-white p-8 text-sm text-stone-500">
          Loading notifications…
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-12 text-center">
          <Bell className="mx-auto h-6 w-6 text-stone-400" />
          <p className="mt-2 text-sm font-medium text-stone-700">
            No notifications match these filters.
          </p>
        </div>
      ) : (
        <div className="space-y-2.5">
          {items.map((notif) => (
            <div
              key={notif.id}
              className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border p-4 transition ${
                notif.is_read
                  ? "border-stone-200 bg-white"
                  : "border-indigo-200 bg-indigo-50/40"
              }`}
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <NotificationTypeBadge type={notif.notification_type} />
                  {!notif.is_read && (
                    <span className="h-2 w-2 rounded-full bg-indigo-600" />
                  )}
                  <span className="text-xs text-stone-400">
                    {formatDateTime(notif.created_at)}
                  </span>
                </div>
                <p className="text-sm font-medium text-stone-900">
                  {notif.message}
                </p>
              </div>

              <button
                type="button"
                onClick={() => handleToggleRead(notif)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
              >
                {notif.is_read ? (
                  <>
                    <MailOpen className="h-3.5 w-3.5" />
                    Mark unread
                  </>
                ) : (
                  <>
                    <Check className="h-3.5 w-3.5 text-emerald-600" />
                    Mark read
                  </>
                )}
              </button>
            </div>
          ))}
        </div>
      )}

      <Pagination
        page={page}
        totalPages={totalPages}
        total={total}
        onPageChange={(next) => void loadNotifications(next)}
      />
    </div>
  );
}
