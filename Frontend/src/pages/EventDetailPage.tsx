import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Calendar,
  MapPin,
  Radio,
  Tag,
  Ticket,
} from "lucide-react";
import { ApiError } from "../api/client";
import { bookingApi, eventApi } from "../api/services";
import { hasPermission } from "../auth/permissions";
import { ReviewsSection } from "../components/ReviewsSection";
import { EventStatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useEventTicketSocket } from "../context/RealtimeContext";
import { useToast } from "../context/ToastContext";
import type { EventResponse } from "../types/api";
import { formatDateTime, formatPrice } from "../utils/format";

export function EventDetailPage() {
  const { eventId } = useParams<{ eventId: string }>();
  const { user } = useAuth();
  const { pushToast } = useToast();

  const [event, setEvent] = useState<EventResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [quantity, setQuantity] = useState(1);
  const [bookingSubmitting, setBookingSubmitting] = useState(false);

  useEffect(() => {
    if (!eventId) return;
    let active = true;
    setLoading(true);
    setError(null);
    eventApi
      .getPublic(eventId)
      .then((data) => {
        if (active) setEvent(data);
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof ApiError ? err.message : "Could not load event.",
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [eventId]);

  const { remainingTickets, setRemainingTickets, socketStatus } =
    useEventTicketSocket(eventId, Boolean(event && event.status === "published"));

  const handleBook = async (e: FormEvent) => {
    e.preventDefault();
    if (!eventId) return;
    setBookingSubmitting(true);
    try {
      const res = await bookingApi.create(eventId, quantity);
      setRemainingTickets(res.remaining_tickets);
      pushToast({
        title: "Booking confirmed",
        description: `Booked ${res.booking.quantity} ticket(s). ${res.remaining_tickets} remaining.`,
        tone: "success",
      });
    } catch (err) {
      pushToast({
        title: "Booking failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setBookingSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="rounded-2xl border border-stone-200 bg-white p-8 text-sm text-stone-500">
        Loading event details…
      </div>
    );
  }

  if (error || !event) {
    return (
      <div className="space-y-4">
        <Link
          to="/events"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-stone-600 hover:text-stone-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to events
        </Link>
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
          {error || "Published event not found."}
        </div>
      </div>
    );
  }

  const eventStarted = new Date(event.starts_at).getTime() <= Date.now();
  const canBook =
    hasPermission(user?.role, "bookings:create") &&
    event.status === "published" &&
    !eventStarted &&
    (remainingTickets === null || remainingTickets > 0);

  return (
    <div className="space-y-6">
      <Link
        to="/events"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-stone-600 hover:text-stone-900"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to events
      </Link>

      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <div className="space-y-6">
          <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <EventStatusBadge status={event.status} />
              <span className="text-lg font-bold text-stone-900">
                {formatPrice(event.ticket_price)}
              </span>
            </div>

            <h1 className="mt-3 text-2xl font-bold tracking-tight text-stone-900">
              {event.title}
            </h1>
            <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-stone-700">
              {event.description}
            </p>

            <div className="mt-5 grid gap-3 border-t border-stone-100 pt-4 text-sm text-stone-700 sm:grid-cols-2">
              <div className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-stone-400" />
                <span>{formatDateTime(event.starts_at)}</span>
              </div>
              <div className="flex items-center gap-2">
                <MapPin className="h-4 w-4 text-stone-400" />
                <span>{event.venue}</span>
              </div>
            </div>

            {(event.categories.length > 0 || event.tags.length > 0) && (
              <div className="mt-4 flex flex-wrap gap-2 border-t border-stone-100 pt-4">
                {event.categories.map((cat) => (
                  <span
                    key={cat.id}
                    className="rounded-full bg-stone-100 px-3 py-1 text-xs font-medium text-stone-800"
                  >
                    {cat.name}
                  </span>
                ))}
                {event.tags.map((t) => (
                  <span
                    key={t}
                    className="inline-flex items-center gap-1 rounded-full border border-stone-200 px-3 py-1 text-xs text-stone-600"
                  >
                    <Tag className="h-3 w-3" />
                    {t}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-xs">
            <h2 className="mb-4 text-lg font-bold text-stone-900">Reviews</h2>
            <ReviewsSection
              eventId={event.id}
              eventStatus={event.status}
              eventOrganizerId={event.organizer_id}
            />
          </div>
        </div>

        <div className="h-fit rounded-2xl border border-stone-200 bg-white p-6 shadow-xs">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-stone-900">Book Tickets</h2>
            <span className="inline-flex items-center gap-1 text-xs font-medium text-stone-600">
              <Radio
                className={`h-3.5 w-3.5 ${
                  socketStatus === "connected"
                    ? "text-emerald-600"
                    : "text-stone-400"
                }`}
              />
              {socketStatus === "connected" ? "Live" : socketStatus}
            </span>
          </div>

          <div className="mt-4 rounded-xl border border-stone-200 bg-stone-50 p-4">
            <div className="flex items-center justify-between text-xs text-stone-500">
              <span>Remaining tickets</span>
              <span>Capacity: {event.total_tickets}</span>
            </div>
            <p className="mt-1 flex items-center gap-2 text-2xl font-bold text-stone-900">
              <Ticket className="h-5 w-5 text-indigo-600" />
              {remainingTickets !== null ? remainingTickets : "—"}
            </p>
          </div>

          <form onSubmit={handleBook} className="mt-4 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-stone-700">
                Quantity
              </label>
              <input
                type="number"
                min={1}
                max={remainingTickets ?? event.total_tickets}
                value={quantity}
                onChange={(e) =>
                  setQuantity(Math.max(1, Number.parseInt(e.target.value, 10) || 1))
                }
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
            </div>

            {eventStarted && (
              <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800">
                This event has already started and can no longer be booked.
              </p>
            )}

            <button
              type="submit"
              disabled={!canBook || bookingSubmitting}
              className="w-full rounded-xl bg-stone-900 py-2.5 text-sm font-semibold text-white transition hover:bg-stone-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {bookingSubmitting
                ? "Confirming…"
                : remainingTickets === 0
                  ? "Sold out"
                  : `Book ${quantity} ticket${quantity > 1 ? "s" : ""}`}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
