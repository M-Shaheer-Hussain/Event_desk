import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Calendar, MapPin, MessageSquare, Ticket, Trash2 } from "lucide-react";
import { ApiError } from "../api/client";
import { bookingApi } from "../api/services";
import { hasPermission } from "../auth/permissions";
import { Pagination } from "../components/Pagination";
import { ReviewsModal } from "../components/ReviewsSection";
import { EventStatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { BookingResponse } from "../types/api";
import { formatDateTime } from "../utils/format";

export function BookingsPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();

  const [bookings, setBookings] = useState<BookingResponse[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [cancellingId, setCancellingId] = useState<string | null>(null);

  const [reviewTarget, setReviewTarget] = useState<BookingResponse | null>(
    null,
  );

  const loadBookings = useCallback(
    async (targetPage = page) => {
      setLoading(true);
      try {
        const res = await bookingApi.listMine(targetPage, 10);
        setBookings(res.items);
        setPage(res.page);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } catch (err) {
        pushToast({
          title: "Could not load bookings",
          description: err instanceof ApiError ? err.message : undefined,
          tone: "error",
        });
      } finally {
        setLoading(false);
      }
    },
    [page, pushToast],
  );

  useEffect(() => {
    void loadBookings(1);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleCancel = async (bookingId: string) => {
    setCancellingId(bookingId);
    try {
      await bookingApi.cancel(bookingId);
      pushToast({ title: "Booking cancelled", tone: "success" });
      await loadBookings(page);
    } catch (err) {
      pushToast({
        title: "Cannot cancel booking",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setCancellingId(null);
    }
  };

  const canCancelAnyOrOwn =
    hasPermission(user?.role, "bookings:cancel_own") ||
    hasPermission(user?.role, "bookings:cancel_any");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-stone-900">
          My Bookings
        </h1>
        <p className="mt-1 text-sm text-stone-500">
          Manage your active tickets or review completed events you attended.
        </p>
      </div>

      {loading ? (
        <div className="rounded-2xl border border-stone-200 bg-white p-8 text-sm text-stone-500">
          Loading bookings…
        </div>
      ) : bookings.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-12 text-center">
          <p className="text-sm font-medium text-stone-700">
            You have no bookings yet.
          </p>
          <Link
            to="/events"
            className="mt-3 inline-block rounded-lg bg-stone-900 px-4 py-2 text-xs font-semibold text-white"
          >
            Browse events
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {bookings.map((booking) => {
            const canCancel =
              canCancelAnyOrOwn &&
              booking.event.status !== "cancelled" &&
              booking.event.status !== "completed";

            return (
              <div
                key={booking.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-stone-200 bg-white p-5 shadow-xs"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <EventStatusBadge status={booking.event.status} />
                    {booking.event.status === "published" ? (
                      <Link
                        to={`/events/${booking.event.id}`}
                        className="text-base font-bold text-stone-900 hover:text-indigo-700"
                      >
                        {booking.event.title}
                      </Link>
                    ) : (
                      <span className="text-base font-bold text-stone-900">
                        {booking.event.title}
                      </span>
                    )}
                  </div>

                  <div className="flex flex-wrap gap-4 text-xs text-stone-600">
                    <span className="flex items-center gap-1">
                      <Calendar className="h-3.5 w-3.5 text-stone-400" />
                      {formatDateTime(booking.event.starts_at)}
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5 text-stone-400" />
                      {booking.event.venue}
                    </span>
                    <span className="flex items-center gap-1 font-semibold text-stone-800">
                      <Ticket className="h-3.5 w-3.5 text-indigo-600" />
                      {booking.quantity} ticket{booking.quantity > 1 ? "s" : ""}
                    </span>
                  </div>
                  <p className="text-[11px] text-stone-400">
                    Booking ID: {booking.id} · Booked{" "}
                    {formatDateTime(booking.created_at)}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {booking.event.status === "completed" && (
                    <button
                      type="button"
                      onClick={() => setReviewTarget(booking)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-stone-200 bg-stone-50 px-3 py-2 text-xs font-semibold text-stone-800 hover:bg-stone-100"
                    >
                      <MessageSquare className="h-3.5 w-3.5" />
                      Write / View Reviews
                    </button>
                  )}

                  {canCancel && (
                    <button
                      type="button"
                      disabled={cancellingId === booking.id}
                      onClick={() => handleCancel(booking.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      {cancellingId === booking.id
                        ? "Cancelling…"
                        : "Cancel booking"}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <Pagination
        page={page}
        totalPages={totalPages}
        total={total}
        onPageChange={(next) => void loadBookings(next)}
      />

      {reviewTarget && (
        <ReviewsModal
          isOpen
          eventId={reviewTarget.event.id}
          eventTitle={reviewTarget.event.title}
          eventStatus={reviewTarget.event.status}
          onClose={() => setReviewTarget(null)}
        />
      )}
    </div>
  );
}
