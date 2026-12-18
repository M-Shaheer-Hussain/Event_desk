export type UserRole = "admin" | "organizer" | "attendee";

export type EventStatus = "draft" | "published" | "cancelled" | "completed";

export type NotificationType = "booking" | "event" | "review";

export interface UserResponse {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  deleted_at?: string | null;
}

export interface UserPageResponse extends PageMeta {
  items: UserResponse[];
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface CategoryResponse {
  id: string;
  name: string;
  description: string | null;
}

export interface EventResponse {
  id: string;
  organizer_id: string;
  categories: CategoryResponse[];
  title: string;
  description: string;
  venue: string;
  starts_at: string;
  ticket_price: string;
  total_tickets: number;
  status: EventStatus;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface PageMeta {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface EventPageResponse extends PageMeta {
  items: EventResponse[];
}

export interface BookingEventResponse {
  id: string;
  title: string;
  venue: string;
  starts_at: string;
  status: EventStatus;
}

export interface BookingResponse {
  id: string;
  event_id: string;
  quantity: number;
  created_at: string;
  event: BookingEventResponse;
}

export interface BookingCreateResponse {
  booking: BookingResponse;
  remaining_tickets: number;
}

export interface BookingPageResponse extends PageMeta {
  items: BookingResponse[];
}

export interface ReviewReplyResponse {
  id: string;
  review_id: string;
  user_id: string;
  comment: string;
  created_at: string;
  updated_at: string;
}

export interface ReviewResponse {
  id: string;
  user_id: string;
  event_id: string;
  rating: number;
  comment: string;
  created_at: string;
  updated_at: string;
  reply: ReviewReplyResponse | null;
}

export interface ReviewPageResponse extends PageMeta {
  items: ReviewResponse[];
}

export interface NotificationResponse {
  id: string;
  notification_type: NotificationType;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface NotificationPageResponse extends PageMeta {
  items: NotificationResponse[];
}

export interface AuditLogResponse {
  id: string;
  actor_user_id: string | null;
  actor_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface AuditLogPageResponse extends PageMeta {
  items: AuditLogResponse[];
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  role?: UserRole;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface ProfileUpdatePayload {
  full_name?: string;
  email?: string;
}

export interface PasswordChangePayload {
  current_password: string;
  new_password: string;
}

export interface CategoryCreatePayload {
  name: string;
  description?: string | null;
}

export interface CategoryUpdatePayload {
  name?: string;
  description?: string | null;
}

export interface EventCreatePayload {
  title: string;
  description: string;
  venue: string;
  starts_at: string;
  ticket_price: number | string;
  total_tickets: number;
  category_ids: string[];
  tags: string[];
}

export interface EventUpdatePayload {
  title?: string;
  description?: string;
  venue?: string;
  starts_at?: string;
  ticket_price?: number | string;
  total_tickets?: number;
  category_ids?: string[];
  tags?: string[];
}

export interface EventListParams {
  page?: number;
  page_size?: number;
  category_id?: string;
  starts_after?: string;
  starts_before?: string;
  tag?: string;
  sort_by?: "date" | "price";
  sort_order?: "asc" | "desc";
}

export interface AuditLogListParams {
  page?: number;
  page_size?: number;
  action?: string;
  entity_type?: string;
  actor_user_id?: string;
}
