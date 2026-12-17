import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ClipboardList, Search, Trash2 } from "lucide-react";
import { ApiError } from "../api/client";
import { auditLogApi, bookingApi } from "../api/services";
import { Pagination } from "../components/Pagination";
import { useToast } from "../context/ToastContext";
import type { AuditLogResponse } from "../types/api";
import { formatDateTime } from "../utils/format";

export function AdminAuditLogsPage() {
  const { pushToast } = useToast();

  const [logs, setLogs] = useState<AuditLogResponse[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);

  const [actionFilter, setActionFilter] = useState("");
  const [entityTypeFilter, setEntityTypeFilter] = useState("");
  const [actorIdFilter, setActorIdFilter] = useState("");

  const [cancelBookingId, setCancelBookingId] = useState("");
  const [cancellingBooking, setCancellingBooking] = useState(false);

  const loadLogs = useCallback(
    async (targetPage = page) => {
      setLoading(true);
      try {
        const res = await auditLogApi.list({
          page: targetPage,
          page_size: 25,
          action: actionFilter.trim() || undefined,
          entity_type: entityTypeFilter.trim() || undefined,
          actor_user_id: actorIdFilter.trim() || undefined,
        });
        setLogs(res.items);
        setPage(res.page);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } catch (err) {
        pushToast({
          title: "Could not load audit logs",
          description: err instanceof ApiError ? err.message : undefined,
          tone: "error",
        });
      } finally {
        setLoading(false);
      }
    },
    [page, actionFilter, entityTypeFilter, actorIdFilter, pushToast],
  );

  useEffect(() => {
    void loadLogs(1);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleFilterSubmit = (e: FormEvent) => {
    e.preventDefault();
    void loadLogs(1);
  };

  const handleAdminCancelBooking = async (bookingId: string) => {
    if (!bookingId.trim()) return;
    setCancellingBooking(true);
    try {
      await bookingApi.cancel(bookingId.trim());
      pushToast({
        title: "Booking cancelled by admin",
        description: `Booking ${bookingId} was cancelled.`,
        tone: "success",
      });
      setCancelBookingId("");
      await loadLogs(1);
    } catch (err) {
      pushToast({
        title: "Could not cancel booking",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setCancellingBooking(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-stone-900">
          Audit Logs
        </h1>
        <p className="mt-1 text-sm text-stone-500">
          Inspect privileged mutations across users, events, and bookings.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
        <form
          onSubmit={handleFilterSubmit}
          className="grid gap-3 rounded-2xl border border-stone-200 bg-white p-4 shadow-xs sm:grid-cols-[1fr_1fr_1fr_auto] sm:items-end"
        >
          <div>
            <label className="block text-[11px] font-semibold text-stone-500">
              Action
            </label>
            <input
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              placeholder="e.g. booking.created"
              className="mt-1 w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-stone-500">
              Entity type
            </label>
            <input
              value={entityTypeFilter}
              onChange={(e) => setEntityTypeFilter(e.target.value)}
              placeholder="user / event / booking"
              className="mt-1 w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-stone-500">
              Actor User UUID
            </label>
            <input
              value={actorIdFilter}
              onChange={(e) => setActorIdFilter(e.target.value)}
              placeholder="Optional UUID"
              className="mt-1 w-full rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-stone-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-stone-800"
          >
            <Search className="h-3.5 w-3.5" />
            Filter
          </button>
        </form>

        <div className="flex flex-col justify-between rounded-2xl border border-stone-200 bg-white p-4 shadow-xs">
          <p className="text-xs font-semibold text-stone-700">
            Admin Override: Cancel Any Booking (bookings:cancel_any)
          </p>
          <div className="mt-2 flex gap-2">
            <input
              value={cancelBookingId}
              onChange={(e) => setCancelBookingId(e.target.value)}
              placeholder="Enter booking UUID…"
              className="min-w-0 flex-1 rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
            />
            <button
              type="button"
              disabled={!cancelBookingId.trim() || cancellingBooking}
              onClick={() => void handleAdminCancelBooking(cancelBookingId)}
              className="inline-flex items-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Cancel
            </button>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="rounded-2xl border border-stone-200 bg-white p-8 text-sm text-stone-500">
          Loading audit logs…
        </div>
      ) : logs.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-12 text-center">
          <ClipboardList className="mx-auto h-6 w-6 text-stone-400" />
          <p className="mt-2 text-sm font-medium text-stone-700">
            No audit log entries match your filter.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-stone-200 bg-white shadow-xs">
          <table className="min-w-full divide-y divide-stone-200 text-left text-sm">
            <thead className="bg-stone-50 text-xs font-semibold text-stone-500 uppercase">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Entity</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {logs.map((entry) => (
                <tr key={entry.id} className="align-top hover:bg-stone-50/70">
                  <td className="px-4 py-3 text-xs whitespace-nowrap text-stone-500">
                    {formatDateTime(entry.created_at)}
                  </td>
                  <td className="px-4 py-3">
                    <span className="rounded-md bg-stone-100 px-2 py-0.5 font-mono text-xs font-semibold text-stone-800">
                      {entry.action}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs text-stone-700">
                    <p className="font-medium">
                      {entry.actor_email || "System"}
                    </p>
                    {entry.actor_user_id && (
                      <p className="font-mono text-[11px] text-stone-400">
                        {entry.actor_user_id}
                      </p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-stone-700">
                    <p className="font-semibold capitalize">
                      {entry.entity_type}
                    </p>
                    <p className="font-mono text-[11px] text-stone-400">
                      {entry.entity_id}
                    </p>
                    {entry.action === "booking.created" && (
                      <button
                        type="button"
                        disabled={cancellingBooking}
                        onClick={() =>
                          void handleAdminCancelBooking(entry.entity_id)
                        }
                        className="mt-1 inline-flex items-center gap-1 rounded border border-rose-200 bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-700 hover:bg-rose-100"
                      >
                        Cancel booking
                      </button>
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-stone-600">
                    {entry.details ? JSON.stringify(entry.details) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Pagination
        page={page}
        totalPages={totalPages}
        total={total}
        onPageChange={(next) => void loadLogs(next)}
      />
    </div>
  );
}
