import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Calendar, MapPin, Search, SlidersHorizontal, Tag, Ticket } from "lucide-react";
import { ApiError } from "../api/client";
import { categoryApi, eventApi } from "../api/services";
import { Pagination } from "../components/Pagination";
import { EventStatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";
import type { CategoryResponse, EventResponse } from "../types/api";
import {
  formatDateTime,
  formatPrice,
  localDateTimeToUtcIso,
} from "../utils/format";

export function EventsPage() {
  const { pushToast } = useToast();

  const [events, setEvents] = useState<EventResponse[]>([]);
  const [categories, setCategories] = useState<CategoryResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);

  const [categoryId, setCategoryId] = useState("");
  const [tag, setTag] = useState("");
  const [startsAfter, setStartsAfter] = useState("");
  const [startsBefore, setStartsBefore] = useState("");
  const [sortBy, setSortBy] = useState<"date" | "price">("date");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc");

  useEffect(() => {
    categoryApi
      .list()
      .then(setCategories)
      .catch(() => setCategories([]));
  }, []);

  const fetchEvents = useCallback(
    async (targetPage: number) => {
      setLoading(true);
      try {
        const res = await eventApi.listPublic({
          page: targetPage,
          page_size: 12,
          category_id: categoryId || undefined,
          tag: tag.trim() || undefined,
          starts_after: startsAfter
            ? localDateTimeToUtcIso(startsAfter)
            : undefined,
          starts_before: startsBefore
            ? localDateTimeToUtcIso(startsBefore)
            : undefined,
          sort_by: sortBy,
          sort_order: sortOrder,
        });
        setEvents(res.items);
        setPage(res.page);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } catch (err) {
        pushToast({
          title: "Could not load events",
          description: err instanceof ApiError ? err.message : undefined,
          tone: "error",
        });
      } finally {
        setLoading(false);
      }
    },
    [categoryId, tag, startsAfter, startsBefore, sortBy, sortOrder, pushToast],
  );

  useEffect(() => {
    void fetchEvents(1);
  }, [fetchEvents]);

  const handleApplyFilters = (e: FormEvent) => {
    e.preventDefault();
    void fetchEvents(1);
  };

  const resetFilters = () => {
    setCategoryId("");
    setTag("");
    setStartsAfter("");
    setStartsBefore("");
    setSortBy("date");
    setSortOrder("asc");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-stone-900">
          Discover Published Events
        </h1>
        <p className="mt-1 text-sm text-stone-500">
          Filter by category, tag, schedule window, or price and view live
          ticket availability.
        </p>
      </div>

      <form
        onSubmit={handleApplyFilters}
        className="rounded-2xl border border-stone-200 bg-white p-4 shadow-xs"
      >
        <div className="mb-3 flex items-center justify-between">
          <span className="flex items-center gap-1.5 text-xs font-semibold text-stone-600 uppercase">
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Filters & Sorting
          </span>
          <button
            type="button"
            onClick={resetFilters}
            className="text-xs font-medium text-stone-500 hover:text-stone-900"
          >
            Reset
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label className="block text-[11px] font-semibold text-stone-500">
              Category
            </label>
            <select
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-sm"
            >
              <option value="">All categories</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-stone-500">
              Tag
            </label>
            <div className="relative mt-1">
              <Search className="pointer-events-none absolute top-2.5 left-2.5 h-4 w-4 text-stone-400" />
              <input
                value={tag}
                onChange={(e) => setTag(e.target.value)}
                placeholder="e.g. python"
                className="w-full rounded-lg border border-stone-300 py-2 pr-3 pl-8 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-stone-500">
              Starts After
            </label>
            <input
              type="datetime-local"
              value={startsAfter}
              onChange={(e) => setStartsAfter(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-stone-500">
              Starts Before
            </label>
            <input
              type="datetime-local"
              value={startsBefore}
              onChange={(e) => setStartsBefore(e.target.value)}
              className="mt-1 w-full rounded-lg border border-stone-300 px-2.5 py-2 text-sm"
            />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-[11px] font-semibold text-stone-500">
                Sort by
              </label>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as "date" | "price")}
                className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-2 py-2 text-sm"
              >
                <option value="date">Date</option>
                <option value="price">Price</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-stone-500">
                Order
              </label>
              <select
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value as "asc" | "desc")}
                className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-2 py-2 text-sm"
              >
                <option value="asc">Asc</option>
                <option value="desc">Desc</option>
              </select>
            </div>
          </div>
        </div>
      </form>

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((idx) => (
            <div
              key={idx}
              className="h-52 animate-pulse rounded-2xl border border-stone-200 bg-white p-5"
            />
          ))}
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-12 text-center">
          <p className="text-sm font-medium text-stone-700">
            No published events match your filters.
          </p>
          <p className="mt-1 text-xs text-stone-500">
            Try clearing filters or check back later.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {events.map((ev) => (
            <Link
              key={ev.id}
              to={`/events/${ev.id}`}
              className="group flex flex-col justify-between rounded-2xl border border-stone-200 bg-white p-5 shadow-xs transition hover:-translate-y-0.5 hover:border-stone-400 hover:shadow-md"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <EventStatusBadge status={ev.status} />
                  <span className="text-sm font-bold text-stone-900">
                    {formatPrice(ev.ticket_price)}
                  </span>
                </div>

                <h2 className="mt-3 text-base font-bold text-stone-900 group-hover:text-indigo-700">
                  {ev.title}
                </h2>
                <p className="mt-1 line-clamp-2 text-xs text-stone-600">
                  {ev.description}
                </p>

                <div className="mt-4 space-y-1.5 text-xs text-stone-600">
                  <p className="flex items-center gap-1.5">
                    <Calendar className="h-3.5 w-3.5 text-stone-400" />
                    {formatDateTime(ev.starts_at)}
                  </p>
                  <p className="flex items-center gap-1.5">
                    <MapPin className="h-3.5 w-3.5 text-stone-400" />
                    <span className="truncate">{ev.venue}</span>
                  </p>
                  <p className="flex items-center gap-1.5">
                    <Ticket className="h-3.5 w-3.5 text-stone-400" />
                    {ev.total_tickets} total tickets
                  </p>
                </div>
              </div>

              {(ev.categories.length > 0 || ev.tags.length > 0) && (
                <div className="mt-4 flex flex-wrap gap-1.5 border-t border-stone-100 pt-3">
                  {ev.categories.map((cat) => (
                    <span
                      key={cat.id}
                      className="rounded-md bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-700"
                    >
                      {cat.name}
                    </span>
                  ))}
                  {ev.tags.map((t) => (
                    <span
                      key={t}
                      className="inline-flex items-center gap-1 rounded-md border border-stone-200 px-2 py-0.5 text-[11px] text-stone-500"
                    >
                      <Tag className="h-2.5 w-2.5" />
                      {t}
                    </span>
                  ))}
                </div>
              )}
            </Link>
          ))}
        </div>
      )}

      <Pagination
        page={page}
        totalPages={totalPages}
        total={total}
        onPageChange={(next) => void fetchEvents(next)}
      />
    </div>
  );
}
