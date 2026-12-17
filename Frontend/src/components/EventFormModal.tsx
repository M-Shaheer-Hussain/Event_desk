import { useEffect, useState, type FormEvent } from "react";
import { X } from "lucide-react";
import { ApiError } from "../api/client";
import { categoryApi, eventApi } from "../api/services";
import type { CategoryResponse, EventResponse } from "../types/api";
import { localDateTimeToUtcIso, toLocalDateTimeInput } from "../utils/format";

interface EventFormModalProps {
  isOpen: boolean;
  editingEvent: EventResponse | null;
  onClose: () => void;
  onSaved: (saved: EventResponse) => void;
}

export function EventFormModal({
  isOpen,
  editingEvent,
  onClose,
  onSaved,
}: EventFormModalProps) {
  const [categories, setCategories] = useState<CategoryResponse[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [venue, setVenue] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [ticketPrice, setTicketPrice] = useState("0.00");
  const [totalTickets, setTotalTickets] = useState("50");
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [tagsInput, setTagsInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    categoryApi
      .list()
      .then(setCategories)
      .catch(() => setCategories([]));
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    setError(null);
    if (editingEvent) {
      setTitle(editingEvent.title);
      setDescription(editingEvent.description);
      setVenue(editingEvent.venue);
      setStartsAt(toLocalDateTimeInput(editingEvent.starts_at));
      setTicketPrice(editingEvent.ticket_price);
      setTotalTickets(String(editingEvent.total_tickets));
      setSelectedCategories(editingEvent.categories.map((c) => c.id));
      setTagsInput(editingEvent.tags.join(", "));
    } else {
      const defaultDate = new Date(Date.now() + 86400000 * 3);
      setTitle("");
      setDescription("");
      setVenue("");
      setStartsAt(toLocalDateTimeInput(defaultDate.toISOString()));
      setTicketPrice("25.00");
      setTotalTickets("50");
      setSelectedCategories([]);
      setTagsInput("");
    }
  }, [isOpen, editingEvent]);

  if (!isOpen) return null;

  const toggleCategory = (id: string) => {
    setSelectedCategories((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    const parsedTickets = Number.parseInt(totalTickets, 10);
    if (!Number.isFinite(parsedTickets) || parsedTickets <= 0) {
      setError("Total tickets must be a positive whole number.");
      return;
    }

    const parsedTags = tagsInput
      .split(",")
      .map((tag) => tag.trim())
      .filter(Boolean);

    const payload = {
      title: title.trim(),
      description: description.trim(),
      venue: venue.trim(),
      starts_at: localDateTimeToUtcIso(startsAt),
      ticket_price: ticketPrice.trim() || "0.00",
      total_tickets: parsedTickets,
      category_ids: selectedCategories,
      tags: parsedTags,
    };

    setSubmitting(true);
    try {
      const saved = editingEvent
        ? await eventApi.update(editingEvent.id, payload)
        : await eventApi.create(payload);
      onSaved(saved);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not save the event.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-stone-900/50 p-4">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-stone-200 bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between border-b border-stone-200 pb-4">
          <div>
            <h2 className="text-lg font-bold text-stone-900">
              {editingEvent ? "Edit Event" : "Create New Event"}
            </h2>
            <p className="text-xs text-stone-500">
              New events start as drafts until published.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Title
            </label>
            <input
              required
              maxLength={200}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Annual Engineering Summit"
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Description
            </label>
            <textarea
              required
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="What attendees can expect…"
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-stone-700">
                Venue
              </label>
              <input
                required
                maxLength={255}
                value={venue}
                onChange={(e) => setVenue(e.target.value)}
                placeholder="Grand Hall, Downtown"
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700">
                Start Date & Time (Local)
              </label>
              <input
                required
                type="datetime-local"
                value={startsAt}
                onChange={(e) => setStartsAt(e.target.value)}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-stone-700">
                Ticket Price (USD)
              </label>
              <input
                required
                type="number"
                step="0.01"
                min="0"
                value={ticketPrice}
                onChange={(e) => setTicketPrice(e.target.value)}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-stone-700">
                Total Ticket Capacity
              </label>
              <input
                required
                type="number"
                min="1"
                step="1"
                value={totalTickets}
                onChange={(e) => setTotalTickets(e.target.value)}
                className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Categories
            </label>
            {categories.length === 0 ? (
              <p className="mt-1 text-xs text-stone-500">
                No categories available yet.
              </p>
            ) : (
              <div className="mt-1.5 flex flex-wrap gap-2">
                {categories.map((cat) => {
                  const active = selectedCategories.includes(cat.id);
                  return (
                    <button
                      key={cat.id}
                      type="button"
                      onClick={() => toggleCategory(cat.id)}
                      className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                        active
                          ? "border-stone-900 bg-stone-900 text-white"
                          : "border-stone-200 bg-stone-50 text-stone-700 hover:bg-stone-100"
                      }`}
                    >
                      {cat.name}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold text-stone-700">
              Tags (comma separated)
            </label>
            <input
              value={tagsInput}
              onChange={(e) => setTagsInput(e.target.value)}
              placeholder="react, networking, workshop"
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2 border-t border-stone-200 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-stone-200 px-4 py-2 text-sm font-medium text-stone-700 hover:bg-stone-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-stone-900 px-4 py-2 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
            >
              {submitting
                ? "Saving…"
                : editingEvent
                  ? "Save changes"
                  : "Create event"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
