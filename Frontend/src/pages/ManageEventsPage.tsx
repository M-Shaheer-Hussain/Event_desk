import { useCallback, useEffect, useState } from "react";
import {
  Ban,
  Calendar,
  CheckCircle2,
  MapPin,
  MessageSquare,
  Pencil,
  Plus,
  Send,
  Trash2,
} from "lucide-react";
import { ApiError } from "../api/client";
import { eventApi } from "../api/services";
import { hasPermission } from "../auth/permissions";
import { EventFormModal } from "../components/EventFormModal";
import { Pagination } from "../components/Pagination";
import { ReviewsModal } from "../components/ReviewsSection";
import { EventStatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { EventResponse } from "../types/api";
import { formatDateTime, formatPrice } from "../utils/format";

export function ManageEventsPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();

  const [events, setEvents] = useState<EventResponse[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingEvent, setEditingEvent] = useState<EventResponse | null>(null);
  const [reviewEvent, setReviewEvent] = useState<EventResponse | null>(null);

  const loadManaged = useCallback(
    async (targetPage = page) => {
      setLoading(true);
      try {
        const res = await eventApi.listManaged(targetPage, 20);
        setEvents(res.items);
        setPage(res.page);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } catch (err) {
        pushToast({
          title: "Could not load managed events",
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
    void loadManaged(1);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const runAction = async (
    eventId: string,
    label: string,
    action: () => Promise<unknown>,
  ) => {
    setBusyId(eventId);
    try {
      await action();
      pushToast({ title: label, tone: "success" });
      await loadManaged();
    } catch (err) {
      pushToast({
        title: "Action failed",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setBusyId(null);
    }
  };

  const canCreate = hasPermission(user?.role, "events:create");
  const canCancel = (ev: EventResponse) =>
    hasPermission(user?.role, "events:cancel_any") ||
    (ev.organizer_id === user?.id &&
      hasPermission(user?.role, "events:cancel_own"));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-stone-900">
            Manage Events
          </h1>
          <p className="mt-1 text-sm text-stone-500">
            Create drafts, publish events, update capacities, mark completion,
            and reply to attendee reviews.
          </p>
        </div>
        {canCreate && (
          <button
            type="button"
            onClick={() => {
              setEditingEvent(null);
              setModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl bg-stone-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
          >
            <Plus className="h-4 w-4" />
            New Event
          </button>
        )}
      </div>

      {loading ? (
        <div className="rounded-2xl border border-stone-200 bg-white p-8 text-sm text-stone-500">
          Loading managed events…
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-12 text-center text-sm text-stone-500">
          No active events found. Create your first draft event to get started.
        </div>
      ) : (
        <div className="space-y-3">
          {events.map((ev) => {
            const isBusy = busyId === ev.id;
            const pastStart = new Date(ev.starts_at).getTime() <= Date.now();
            return (
              <div
                key={ev.id}
                className="rounded-2xl border border-stone-200 bg-white p-5 shadow-xs"
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <EventStatusBadge status={ev.status} />
                      <h2 className="text-base font-bold text-stone-900">
                        {ev.title}
                      </h2>
                      <span className="text-xs font-semibold text-stone-600">
                        {formatPrice(ev.ticket_price)} · {ev.total_tickets}{" "}
                        tickets
                      </span>
                    </div>

                    <div className="flex flex-wrap gap-4 text-xs text-stone-600">
                      <span className="flex items-center gap-1">
                        <Calendar className="h-3.5 w-3.5 text-stone-400" />
                        {formatDateTime(ev.starts_at)}
                      </span>
                      <span className="flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5 text-stone-400" />
                        {ev.venue}
                      </span>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      disabled={isBusy}
                      onClick={() => {
                        setEditingEvent(ev);
                        setModalOpen(true);
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-stone-200 px-2.5 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                      Edit
                    </button>

                    {ev.status === "draft" && (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() =>
                          runAction(ev.id, "Event published", () =>
                            eventApi.publish(ev.id),
                          )
                        }
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                      >
                        <Send className="h-3.5 w-3.5" />
                        Publish
                      </button>
                    )}

                    {ev.status === "published" && (
                      <button
                        type="button"
                        disabled={isBusy}
                        title={
                          pastStart
                            ? "Mark event completed"
                            : "Can only complete after start time"
                        }
                        onClick={() =>
                          runAction(ev.id, "Event marked completed", () =>
                            eventApi.complete(ev.id),
                          )
                        }
                        className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Complete
                      </button>
                    )}

                    {(ev.status === "draft" || ev.status === "published") &&
                      canCancel(ev) && (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() =>
                            runAction(ev.id, "Event cancelled", () =>
                              eventApi.cancel(ev.id),
                            )
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-50"
                        >
                          <Ban className="h-3.5 w-3.5" />
                          Cancel
                        </button>
                      )}

                    <button
                      type="button"
                      onClick={() => setReviewEvent(ev)}
                      className="inline-flex items-center gap-1 rounded-lg border border-stone-200 px-2.5 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      <MessageSquare className="h-3.5 w-3.5" />
                      Reviews
                    </button>

                    <button
                      type="button"
                      disabled={isBusy}
                      onClick={() =>
                        runAction(ev.id, "Event soft-deleted", () =>
                          eventApi.softDelete(ev.id),
                        )
                      }
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Delete
                    </button>
                  </div>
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
        onPageChange={(next) => void loadManaged(next)}
      />

      <EventFormModal
        isOpen={modalOpen}
        editingEvent={editingEvent}
        onClose={() => setModalOpen(false)}
        onSaved={() => {
          setModalOpen(false);
          pushToast({
            title: editingEvent ? "Event updated" : "Event created",
            tone: "success",
          });
          void loadManaged();
        }}
      />

      {reviewEvent && (
        <ReviewsModal
          isOpen
          eventId={reviewEvent.id}
          eventTitle={reviewEvent.title}
          eventStatus={reviewEvent.status}
          eventOrganizerId={reviewEvent.organizer_id}
          onClose={() => setReviewEvent(null)}
        />
      )}
    </div>
  );
}
