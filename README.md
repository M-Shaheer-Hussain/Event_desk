# EventDesk

EventDesk is a full-stack event operations, ticketing, and review platform built with **FastAPI**, **PostgreSQL** (async SQLAlchemy + Alembic), and a **React + TypeScript + Tailwind CSS** frontend (`Frontend/`).

## Key Features

- **Authentication & Sessions (`/auth`)**: Intentional `@gmail.com`-only account policy (enforced consistently across registration, login, profile updates, and admin bootstrap), JWT access tokens, rotating family-tracked SHA-256 refresh tokens with reuse detection, per-IP/per-email/per-token rate limiting, and logout revocation.
- **Role-Based Access Control**: Three roles (`admin`, `organizer`, `attendee`) backed by database `roles`, `permissions`, and `role_permissions` tables:
  - **Attendee**: Discover published events, filter/sort by category/tag/date/price, book and cancel tickets, receive notifications, and review completed events they booked.
  - **Organizer**: All attendee capabilities plus creating, editing, publishing, completing, cancelling, and soft-deleting their own events, and replying to reviews on their events.
  - **Admin**: Full platform oversight—user role/status management, soft-delete/restore users, category management, managing/cancelling any event or booking, moderating reviews, and viewing audit logs.
- **Live Real-Time Updates**:
  - `WS /ws/events/{event_id}` broadcasts live remaining ticket counts on bookings and cancellations (enforces `CORS_ORIGINS` origin check and per-event connection cap).
  - `WS /ws/notifications` delivers real-time booking, event, and review notifications using post-connect token authentication.
  - **Single-worker limit**: `RealtimeManager` stores active WebSocket connections in process memory, so run Uvicorn as a single worker (`--workers 1`) unless backed by an external pub/sub broker such as Redis.
- **Automated Maintenance**: On startup, a periodic background task (`EventMaintenanceService`, running every 60 seconds) sends 24-hour reminder notifications to booked attendees and automatically transitions past-start published events to `completed`.
- **Audit Logging**: Tracks key mutations (user role changes, event creation/cancellation, booking creation/cancellation) in `audit_logs`.

## Prerequisites

- **Python** `>= 3.12` and [`uv`](https://docs.astral.sh/uv/)
- **PostgreSQL** (running locally or accessible over TCP)
- **Node.js** `>= 20` and `npm` (for `Frontend/`)

## Installation

### 1. Backend Setup

1. Clone the repository and enter the project directory:
   ```bash
   cd event-desk
   ```
2. Install Python dependencies with `uv`:
   ```bash
   uv sync
   ```
3. Create your environment file from `.env.example`:
   ```bash
   cp .env.example .env
   ```
4. Edit `.env` with valid settings before your first run:
   - `DATABASE_URL`: PostgreSQL asyncpg connection string (e.g. `postgresql+asyncpg://postgres:postgres@localhost:5432/event_desk`).
   - `JWT_SECRET_KEY`: A long random secret string.
   - `JWT_ALGORITHM`: Set to `HS256`.
   - `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS`: Token lifetimes (e.g. `100` and `70`).
   - `DB_POOL_SIZE` / `DB_MAX_OVERFLOW`: Integer pool settings (e.g. `5` and `10`).
   - `ADMIN_EMAIL`: Must be a valid `@gmail.com` address (intentional product policy, bootstrapped on first startup).
   - `ADMIN_PASSWORD`: Must be at least 8 characters and include **lowercase, uppercase, numeric, and special** characters.
   - `CORS_ORIGINS`: Allowed browser origins for CORS and WebSocket `Origin` validation (defaults to `["http://localhost:5173"]`).

### 2. Frontend Setup

1. Install Node dependencies inside `Frontend/`:
   ```bash
   cd Frontend
   npm install
   ```
2. Optionally create `Frontend/.env` from `Frontend/.env.example` (defaults already target `http://127.0.0.1:8000`):
   ```bash
   cp .env.example .env
   ```

## First Run (Database & Startup)

1. **Create the PostgreSQL database** (if it does not exist yet):
   ```bash
   createdb event_desk
   ```
   *(Or create it via `psql`: `CREATE DATABASE event_desk;`)*

2. **Apply Alembic migrations** from the repository root:
   ```bash
   uv run --with alembic alembic upgrade head
   ```
   > **Note (existing baseline databases):** If your database already has the original `users` and `refresh_tokens` tables matching revision `0001_auth_tables`, stamp that baseline first, then upgrade:
   > ```bash
   > uv run --with alembic alembic stamp 0001_auth_tables
   > uv run --with alembic alembic upgrade head
   > ```

3. **Start the backend server** (from the repository root):
   ```bash
   uv run uvicorn src.event_desk.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   On first startup, the app's `lifespan` handler automatically creates the single `admin` account using `ADMIN_EMAIL` and `ADMIN_PASSWORD` from `.env` and starts the background event-maintenance task.
   - Interactive API docs (Swagger UI): `http://127.0.0.1:8000/docs`
   - ReDoc: `http://127.0.0.1:8000/redoc`

4. **Start the frontend dev server** (in a second terminal):
   ```bash
   cd Frontend
   npm run dev
   ```
   Open `http://localhost:5173` in your browser. You can sign in immediately with your `.env` `ADMIN_EMAIL` / `ADMIN_PASSWORD`, or register new attendee accounts (`@gmail.com`) via `/register` and promote users to `organizer` from **Users & Roles**.

## Running After Initial Setup

Once the database is migrated and initialized:

- **Backend**:
  ```bash
  uv run uvicorn src.event_desk.main:app --host 127.0.0.1 --port 8000
  ```
- **Frontend**:
  ```bash
  cd Frontend && npm run dev
  ```
- **Frontend production build**:
  ```bash
  cd Frontend && npm run build
  ```
