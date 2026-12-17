import { useCallback, useEffect, useState, type FormEvent } from "react";
import { MessageSquareReply, Pencil, Star, Trash2, X } from "lucide-react";
import { ApiError } from "../api/client";
import { reviewApi } from "../api/services";
import { hasPermission } from "../auth/permissions";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { EventStatus, ReviewResponse } from "../types/api";
import { formatDateTime } from "../utils/format";
import { Pagination } from "./Pagination";

interface ReviewsSectionProps {
  eventId: string;
  eventStatus: EventStatus;
  eventOrganizerId?: string;
}

export function ReviewsSection({
  eventId,
  eventStatus,
  eventOrganizerId,
}: ReviewsSectionProps) {
  const { user } = useAuth();
  const { pushToast } = useToast();

  const [reviews, setReviews] = useState<ReviewResponse[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);

  const [newRating, setNewRating] = useState(5);
  const [newComment, setNewComment] = useState("");
  const [submittingNew, setSubmittingNew] = useState(false);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editRating, setEditRating] = useState(5);
  const [editComment, setEditComment] = useState("");

  const [replyingId, setReplyingId] = useState<string | null>(null);
  const [replyComment, setReplyComment] = useState("");

  const loadReviews = useCallback(
    async (targetPage = page) => {
      setLoading(true);
      try {
        const res = await reviewApi.listForEvent(eventId, targetPage, 10);
        setReviews(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
        setPage(res.page);
      } catch (err) {
        pushToast({
          title: "Could not load reviews",
          description: err instanceof ApiError ? err.message : undefined,
          tone: "error",
        });
      } finally {
        setLoading(false);
      }
    },
    [eventId, page, pushToast],
  );

  useEffect(() => {
    void loadReviews(1);
  }, [eventId]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleCreateReview = async (e: FormEvent) => {
    e.preventDefault();
    setSubmittingNew(true);
    try {
      await reviewApi.create(eventId, {
        rating: newRating,
        comment: newComment.trim(),
      });
      setNewComment("");
      setNewRating(5);
      pushToast({ title: "Review posted", tone: "success" });
      await loadReviews(1);
    } catch (err) {
      pushToast({
        title: "Cannot submit review",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    } finally {
      setSubmittingNew(false);
    }
  };

  const handleSaveEdit = async (reviewId: string) => {
    try {
      await reviewApi.update(reviewId, {
        rating: editRating,
        comment: editComment.trim(),
      });
      setEditingId(null);
      pushToast({ title: "Review updated", tone: "success" });
      await loadReviews(page);
    } catch (err) {
      pushToast({
        title: "Could not update review",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    }
  };

  const handleDeleteReview = async (reviewId: string) => {
    try {
      await reviewApi.delete(reviewId);
      pushToast({ title: "Review deleted", tone: "success" });
      await loadReviews(page);
    } catch (err) {
      pushToast({
        title: "Could not delete review",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    }
  };

  const handleCreateReply = async (reviewId: string) => {
    try {
      await reviewApi.reply(reviewId, replyComment.trim());
      setReplyingId(null);
      setReplyComment("");
      pushToast({ title: "Reply posted", tone: "success" });
      await loadReviews(page);
    } catch (err) {
      pushToast({
        title: "Could not post reply",
        description: err instanceof ApiError ? err.message : undefined,
        tone: "error",
      });
    }
  };

  const canCreate =
    eventStatus === "completed" &&
    hasPermission(user?.role, "reviews:create_if_booked");

  const canManageReview = (review: ReviewResponse) => {
    if (!user) return false;
    if (hasPermission(user.role, "reviews:manage_any")) return true;
    return (
      review.user_id === user.id &&
      hasPermission(user.role, "reviews:manage_own")
    );
  };

  const canReplyToReview = (review: ReviewResponse) => {
    if (!user || review.reply !== null || review.user_id === user.id) {
      return false;
    }
    if (hasPermission(user.role, "reviews:reply_any")) return true;
    return (
      Boolean(eventOrganizerId) &&
      eventOrganizerId === user.id &&
      hasPermission(user.role, "reviews:reply_on_own_event")
    );
  };

  return (
    <div className="space-y-5">
      {canCreate && (
        <form
          onSubmit={handleCreateReview}
          className="rounded-xl border border-stone-200 bg-stone-50 p-4 space-y-3"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-sm font-semibold text-stone-900">
              Leave a Review
            </h4>
            <div className="flex items-center gap-1">
              {[1, 2, 3, 4, 5].map((star) => (
                <button
                  key={star}
                  type="button"
                  onClick={() => setNewRating(star)}
                  className="p-0.5"
                  aria-label={`Rate ${star} stars`}
                >
                  <Star
                    className={`h-4 w-4 ${
                      star <= newRating
                        ? "fill-amber-400 text-amber-500"
                        : "text-stone-300"
                    }`}
                  />
                </button>
              ))}
            </div>
          </div>
          <textarea
            required
            maxLength={500}
            rows={2}
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            placeholder="Share your experience attending this event…"
            className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-stone-900 focus:outline-none"
          />
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={submittingNew}
              className="rounded-lg bg-stone-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
            >
              {submittingNew ? "Submitting…" : "Post review"}
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <p className="text-sm text-stone-500">Loading reviews…</p>
      ) : reviews.length === 0 ? (
        <p className="rounded-xl border border-dashed border-stone-200 p-6 text-center text-sm text-stone-500">
          No reviews yet for this event.
        </p>
      ) : (
        <div className="space-y-3">
          {reviews.map((review) => (
            <div
              key={review.id}
              className="rounded-xl border border-stone-200 bg-white p-4"
            >
              {editingId === review.id ? (
                <div className="space-y-2.5">
                  <div className="flex items-center gap-1">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        key={star}
                        type="button"
                        onClick={() => setEditRating(star)}
                      >
                        <Star
                          className={`h-4 w-4 ${
                            star <= editRating
                              ? "fill-amber-400 text-amber-500"
                              : "text-stone-300"
                          }`}
                        />
                      </button>
                    ))}
                  </div>
                  <textarea
                    rows={2}
                    maxLength={500}
                    value={editComment}
                    onChange={(e) => setEditComment(e.target.value)}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setEditingId(null)}
                      className="rounded-lg border border-stone-200 px-3 py-1 text-xs font-medium text-stone-700"
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={() => handleSaveEdit(review.id)}
                      className="rounded-lg bg-stone-900 px-3 py-1 text-xs font-semibold text-white"
                    >
                      Save
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-1">
                        {[1, 2, 3, 4, 5].map((star) => (
                          <Star
                            key={star}
                            className={`h-3.5 w-3.5 ${
                              star <= review.rating
                                ? "fill-amber-400 text-amber-500"
                                : "text-stone-200"
                            }`}
                          />
                        ))}
                        <span className="ml-2 text-xs text-stone-400">
                          {formatDateTime(review.created_at)}
                        </span>
                      </div>
                      <p className="mt-2 text-sm text-stone-800">
                        {review.comment}
                      </p>
                    </div>

                    <div className="flex items-center gap-1">
                      {canReplyToReview(review) && (
                        <button
                          type="button"
                          onClick={() => {
                            setReplyingId(review.id);
                            setReplyComment("");
                          }}
                          className="rounded-md p-1.5 text-stone-500 hover:bg-stone-100 hover:text-stone-900"
                          title="Reply to review"
                        >
                          <MessageSquareReply className="h-4 w-4" />
                        </button>
                      )}
                      {canManageReview(review) && (
                        <>
                          <button
                            type="button"
                            onClick={() => {
                              setEditingId(review.id);
                              setEditRating(review.rating);
                              setEditComment(review.comment);
                            }}
                            className="rounded-md p-1.5 text-stone-500 hover:bg-stone-100 hover:text-stone-900"
                            title="Edit review"
                          >
                            <Pencil className="h-4 w-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteReview(review.id)}
                            className="rounded-md p-1.5 text-rose-500 hover:bg-rose-50 hover:text-rose-700"
                            title="Delete review"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </>
                      )}
                    </div>
                  </div>

                  {review.reply && (
                    <div className="mt-3 rounded-lg border border-stone-200 bg-stone-50 px-3 py-2.5">
                      <p className="text-[11px] font-semibold tracking-wide text-stone-500 uppercase">
                        Organizer / Admin Reply ·{" "}
                        {formatDateTime(review.reply.created_at)}
                      </p>
                      <p className="mt-1 text-sm text-stone-700">
                        {review.reply.comment}
                      </p>
                    </div>
                  )}

                  {replyingId === review.id && (
                    <div className="mt-3 space-y-2 rounded-lg border border-stone-200 bg-stone-50 p-3">
                      <textarea
                        rows={2}
                        maxLength={500}
                        value={replyComment}
                        onChange={(e) => setReplyComment(e.target.value)}
                        placeholder="Write a reply to this attendee…"
                        className="w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                      />
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => setReplyingId(null)}
                          className="rounded-lg border border-stone-200 bg-white px-3 py-1 text-xs font-medium text-stone-700"
                        >
                          Cancel
                        </button>
                        <button
                          type="button"
                          disabled={!replyComment.trim()}
                          onClick={() => handleCreateReply(review.id)}
                          className="rounded-lg bg-stone-900 px-3 py-1 text-xs font-semibold text-white disabled:opacity-50"
                        >
                          Send reply
                        </button>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          ))}
        </div>
      )}

      <Pagination
        page={page}
        totalPages={totalPages}
        total={total}
        onPageChange={(next) => void loadReviews(next)}
      />
    </div>
  );
}

interface ReviewsModalProps {
  isOpen: boolean;
  eventTitle: string;
  eventId: string;
  eventStatus: EventStatus;
  eventOrganizerId?: string;
  onClose: () => void;
}

export function ReviewsModal({
  isOpen,
  eventTitle,
  eventId,
  eventStatus,
  eventOrganizerId,
  onClose,
}: ReviewsModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-stone-900/50 p-4">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-stone-200 bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between border-b border-stone-200 pb-3">
          <div>
            <h3 className="text-lg font-bold text-stone-900">{eventTitle}</h3>
            <p className="text-xs text-stone-500">Event Reviews & Replies</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <ReviewsSection
          eventId={eventId}
          eventStatus={eventStatus}
          eventOrganizerId={eventOrganizerId}
        />
      </div>
    </div>
  );
}
