import { apiRequest } from "./client";
import type {
  AuditLogListParams,
  AuditLogPageResponse,
  BookingCreateResponse,
  BookingPageResponse,
  CategoryCreatePayload,
  CategoryResponse,
  CategoryUpdatePayload,
  EventCreatePayload,
  EventListParams,
  EventPageResponse,
  EventResponse,
  EventUpdatePayload,
  LoginPayload,
  NotificationPageResponse,
  NotificationResponse,
  NotificationType,
  PasswordChangePayload,
  ProfileUpdatePayload,
  RegisterPayload,
  ReviewPageResponse,
  ReviewReplyResponse,
  ReviewResponse,
  TokenResponse,
  UserPageResponse,
  UserResponse,
  UserRole,
} from "../types/api";

export const authApi = {
  register: (payload: RegisterPayload) =>
    apiRequest<UserResponse>("/auth/register", {
      method: "POST",
      body: payload,
      auth: false,
    }),

  login: (payload: LoginPayload) =>
    apiRequest<TokenResponse>("/auth/login", {
      method: "POST",
      body: payload,
      auth: false,
    }),

  refresh: (refreshToken: string) =>
    apiRequest<TokenResponse>("/auth/refresh", {
      method: "POST",
      body: { refresh_token: refreshToken },
      auth: false,
    }),

  logout: (refreshToken: string) =>
    apiRequest<void>("/auth/logout", {
      method: "POST",
      body: { refresh_token: refreshToken },
      auth: false,
    }),
};

export const userApi = {
  getMe: () => apiRequest<UserResponse>("/users/me"),

  updateMe: (payload: ProfileUpdatePayload) =>
    apiRequest<UserResponse>("/users/me", {
      method: "PATCH",
      body: payload,
    }),

  changePassword: (payload: PasswordChangePayload) =>
    apiRequest<void>("/users/me/password", {
      method: "PATCH",
      body: payload,
    }),

  adminListUsers: (includeDeleted = false, page = 1, page_size = 20) =>
    apiRequest<UserPageResponse>("/admin/users", {
      query: { include_deleted: includeDeleted, page, page_size },
    }),

  adminUpdateRole: (userId: string, role: UserRole) =>
    apiRequest<UserResponse>(`/admin/users/${userId}/role`, {
      method: "PATCH",
      body: { role },
    }),

  adminUpdateStatus: (userId: string, is_active: boolean) =>
    apiRequest<UserResponse>(`/admin/users/${userId}/status`, {
      method: "PATCH",
      body: { is_active },
    }),

  adminSoftDeleteUser: (userId: string) =>
    apiRequest<void>(`/admin/users/${userId}`, {
      method: "DELETE",
    }),

  adminRestoreUser: (userId: string) =>
    apiRequest<UserResponse>(`/admin/users/${userId}/restore`, {
      method: "POST",
    }),
};

export const categoryApi = {
  list: () => apiRequest<CategoryResponse[]>("/categories"),

  adminCreate: (payload: CategoryCreatePayload) =>
    apiRequest<CategoryResponse>("/admin/categories", {
      method: "POST",
      body: payload,
    }),

  adminUpdate: (categoryId: string, payload: CategoryUpdatePayload) =>
    apiRequest<CategoryResponse>(`/admin/categories/${categoryId}`, {
      method: "PATCH",
      body: payload,
    }),

  adminDelete: (categoryId: string) =>
    apiRequest<void>(`/admin/categories/${categoryId}`, {
      method: "DELETE",
    }),
};

export const eventApi = {
  listPublic: (params: EventListParams = {}) =>
    apiRequest<EventPageResponse>("/events", {
      query: { ...params },
    }),

  listManaged: (page = 1, page_size = 20) =>
    apiRequest<EventPageResponse>("/events/managed", {
      query: { page, page_size },
    }),

  getPublic: (eventId: string) =>
    apiRequest<EventResponse>(`/events/${eventId}`),

  create: (payload: EventCreatePayload) =>
    apiRequest<EventResponse>("/events", {
      method: "POST",
      body: payload,
    }),

  update: (eventId: string, payload: EventUpdatePayload) =>
    apiRequest<EventResponse>(`/events/${eventId}`, {
      method: "PATCH",
      body: payload,
    }),

  publish: (eventId: string) =>
    apiRequest<EventResponse>(`/events/${eventId}/publish`, {
      method: "POST",
    }),

  cancel: (eventId: string) =>
    apiRequest<EventResponse>(`/events/${eventId}/cancel`, {
      method: "POST",
    }),

  complete: (eventId: string) =>
    apiRequest<EventResponse>(`/events/${eventId}/complete`, {
      method: "POST",
    }),

  softDelete: (eventId: string) =>
    apiRequest<void>(`/events/${eventId}`, {
      method: "DELETE",
    }),
};

export const bookingApi = {
  create: (eventId: string, quantity: number) =>
    apiRequest<BookingCreateResponse>(`/events/${eventId}/bookings`, {
      method: "POST",
      body: { quantity },
    }),

  listMine: (page = 1, page_size = 20) =>
    apiRequest<BookingPageResponse>("/bookings/me", {
      query: { page, page_size },
    }),

  cancel: (bookingId: string) =>
    apiRequest<void>(`/bookings/${bookingId}`, {
      method: "DELETE",
    }),
};

export const reviewApi = {
  listForEvent: (eventId: string, page = 1, page_size = 20) =>
    apiRequest<ReviewPageResponse>(`/events/${eventId}/reviews`, {
      query: { page, page_size },
    }),

  create: (eventId: string, payload: { rating: number; comment: string }) =>
    apiRequest<ReviewResponse>(`/events/${eventId}/reviews`, {
      method: "POST",
      body: payload,
    }),

  update: (reviewId: string, payload: { rating?: number; comment?: string }) =>
    apiRequest<ReviewResponse>(`/reviews/${reviewId}`, {
      method: "PATCH",
      body: payload,
    }),

  delete: (reviewId: string) =>
    apiRequest<void>(`/reviews/${reviewId}`, {
      method: "DELETE",
    }),

  reply: (reviewId: string, comment: string) =>
    apiRequest<ReviewReplyResponse>(`/reviews/${reviewId}/reply`, {
      method: "POST",
      body: { comment },
    }),
};

export const notificationApi = {
  listMine: (params: {
    page?: number;
    page_size?: number;
    notification_type?: NotificationType;
    is_read?: boolean;
  }) =>
    apiRequest<NotificationPageResponse>("/notifications", {
      query: params,
    }),

  setReadStatus: (notificationId: string, is_read: boolean) =>
    apiRequest<NotificationResponse>(`/notifications/${notificationId}`, {
      method: "PATCH",
      body: { is_read },
    }),
};

export const auditLogApi = {
  list: (params: AuditLogListParams = {}) =>
    apiRequest<AuditLogPageResponse>("/admin/audit-logs", {
      query: { ...params },
    }),
};
