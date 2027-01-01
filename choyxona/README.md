# Choyxona — Restaurant Management System

A full-stack management system for an Uzbek teahouse ("Choyxona"): a public customer
website, a role-based staff dashboard, a REST API, a Telegram bot and reporting.

- **Backend:** Python 3.12, Django 5, Django REST Framework, SimpleJWT, PostgreSQL, drf-spectacular (OpenAPI/Swagger), openpyxl (Excel export)
- **Frontend:** React 18, Vite 5, Tailwind CSS 3, React Router 6, Axios, ApexCharts, react-hot-toast, lucide-react icons
- **Colors:** one accent ramp (tea green), one warm neutral ramp and four status ramps, generated in OKLCH and stored in `frontend/src/theme/palette.js` (consumed by `tailwind.config.js` and the charts)
- **Telegram bot:** Aiogram 3 (long polling) calling the backend `/api/bot/` endpoints
- **Infra:** Docker Compose (PostgreSQL 16, Gunicorn, nginx, bot)
- **Tests:** pytest / pytest-django (backend), Vitest + Testing Library (frontend), pytest-asyncio (bot)

---

## Features

### Customer website
- Home page with hero, live open/closed status, featured dishes
- Menu with categories, search, availability, images, ratings; item detail page with reviews
- Cart and checkout (takeaway or dine-in with table selection)
- Table reservation with live availability and overlap prevention
- Order tracking by order number (status timeline) and cancellation
- Reviews for orders and dishes
- Account area: profile editing, Telegram link code, order history, reservations, reviews, password change
- Contact page with working hours and map link
- Uzbek / Russian language switch, light / dark theme, responsive layout, loading / error / empty states

### Staff dashboard (`/admin`)
- Role-aware navigation and pages: dashboard (KPIs, charts, live orders), orders workflow board,
  reservations, tables, menu management (categories + items), warehouse (ingredients + stock movements),
  recipes (ingredients per dish), payments and refunds, expenses (+ categories), staff management,
  reviews moderation and replies, in-app notifications, reports with Excel export, audit log, restaurant settings
- Order workflow: `NEW → ACCEPTED → PREPARING → READY → SERVED → COMPLETED`, plus `reject` and `cancel`
- Reservation workflow: `PENDING → CONFIRMED → COMPLETED / NO_SHOW`, plus `reject` and `cancel`
- Stock is reserved (not deducted) when an order is accepted, deducted when the order completes and
  released when it is cancelled or rejected — all inside atomic database transactions with
  `select_for_update()` row locks to prevent double booking and negative stock
- Payments: full/partial payment, refunds, receipt endpoint; payment status derived automatically
- Notifications: in-app notifications for every role plus optional Telegram mirror
- Reports: dashboard, summary (revenue, expenses, profit estimate, top items, stock consumption,
  payment methods, order/reservation stats) and `.xlsx` export

### Roles and isolation

| Role | Typical access |
|------|----------------|
| `SUPER_ADMIN` | Everything, all restaurants |
| `OWNER` | Full access to own restaurant, reports, export, audit log, settings, staff |
| `MANAGER` | Operations, menu, warehouse, recipes, reports, reviews, expenses, staff (except owners) |
| `WAITER` | Orders (accept/complete/cancel), reservations, tables, menu view, own profile |
| `COOK` | Active orders (prepare/ready), recipes view |
| `CASHIER` | Orders, payments, refunds, reservations, reports summary |
| `WAREHOUSE_MANAGER` | Warehouse ingredients, stock movements, recipes view |
| `CUSTOMER` | Own orders, reservations, reviews, profile |

Every domain model carries a `restaurant` foreign key. Staff queries are scoped to
`request.user.restaurant`; superusers see all restaurants; customers only ever see their own records.
Object access is enforced server-side in viewsets and services (not just in the UI).

---

## Repository layout

```
choyxona/
├── backend/                 Django project
│   ├── core/                settings (base/development/production/testing), urls, permissions, pagination,
│   │                        exceptions, mixins, AuditLog model
│   ├── apps/
│   │   ├── users/           custom User, JWT auth, staff management, Telegram link codes, seed_demo
│   │   ├── restaurants/     restaurant settings, public info
│   │   ├── menu/            categories, menu items
│   │   ├── warehouse/       ingredients, stock movements, stock service
│   │   ├── recipes/         recipe items + reserve/deduct/release services
│   │   ├── tables/          tables and availability
│   │   ├── reservations/    reservations + overlap-safe service
│   │   ├── orders/          orders, order items, workflow service, receipts
│   │   ├── payments/        payments, refunds
│   │   ├── expenses/        expense categories, expenses
│   │   ├── reviews/         reviews, replies, moderation, rating recalculation
│   │   ├── notifications/   in-app notifications, Telegram sender, /api/bot/ endpoints
│   │   └── reports/         report services, Excel export, audit log endpoint
│   └── tests/               pytest suite
├── frontend/                React + Vite app (customer site + admin dashboard)
│   ├── src/api/             axios client with JWT refresh interceptor
│   ├── src/contexts/        Auth, Cart, I18n (uz/ru), Theme
│   ├── src/pages/customer/  public site pages
│   ├── src/pages/admin/     dashboard pages
│   ├── src/components/      shared UI primitives
│   ├── src/test/            Vitest tests
│   ├── Dockerfile / nginx.conf
├── bot/                     Aiogram 3 Telegram bot
│   ├── main.py, config.py, api.py, cart.py, formatters.py, keyboards.py
│   ├── handlers/            common, menu, orders, reservations, reviews, admin
│   └── tests/               pytest-asyncio suite (mocked backend)
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Quick start (local, without Docker)

### 1. Prerequisites
- Python 3.11+ (3.12 recommended)
- Node.js 20+ and npm
- PostgreSQL 14+ (optional for a quick start: `DB_ENGINE=sqlite` works for local development; Docker always uses PostgreSQL)

### 2. Configure environment
```bash
cd choyxona
cp .env.example .env
# Edit .env: set DJANGO_SECRET_KEY, POSTGRES_* credentials, BOT_API_KEY and TELEGRAM_BOT_TOKEN.
```
For a quick run without PostgreSQL, set `DB_ENGINE=sqlite` in `.env`.

### 3. Backend
```bash
cd choyxona
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt -r backend/requirements-dev.txt -r bot/requirements-dev.txt

# Create the database in PostgreSQL if you use it:
#   createdb choyxona   (or: CREATE USER choyxona WITH PASSWORD '...'; CREATE DATABASE choyxona OWNER choyxona;)

cd backend
python manage.py migrate
python manage.py createsuperuser      # optional Django admin account
python manage.py seed_demo            # optional demo data (see below)
python manage.py runserver 0.0.0.0:8000
```
- API base: `http://127.0.0.1:8000/api/`
- Swagger UI: `http://127.0.0.1:8000/api/docs/` · ReDoc: `/api/redoc/` · schema: `/api/schema/`
- Django Admin: `http://127.0.0.1:8000/admin/`
- Health: `http://127.0.0.1:8000/api/health/`

### 4. Frontend
```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173 (proxies /api, /media, /static to 127.0.0.1:8000)
```
Build for production: `npm run build` (output in `frontend/dist`).

### 5. Telegram bot
```bash
cd choyxona
source .venv/bin/activate
python -m bot.main
```
The bot reads `TELEGRAM_BOT_TOKEN`, `BOT_API_KEY` and `BACKEND_API_URL` (default `http://localhost:8000/api/bot`)
from the environment or the root `.env`. `BOT_API_KEY` must match the backend value.
The backend must be running. The bot has no database access of its own; every action goes through
`/api/bot/` with the shared `X-Bot-Token` header and the sender's `X-Telegram-Id`.

To link a Telegram account: log in on the website, open **Account → Telegram**, get the one-time code,
then send `/link <code>` to the bot.

---

## Docker Compose

```bash
cd choyxona
cp .env.example .env     # set strong DJANGO_SECRET_KEY, POSTGRES_PASSWORD, BOT_API_KEY, TELEGRAM_BOT_TOKEN
docker compose up -d --build
docker compose exec backend python manage.py seed_demo     # optional demo data
```
Services:
- `db` — PostgreSQL 16 with a named volume `postgres_data`
- `backend` — migrations + collectstatic + Gunicorn on port `8000` (also reachable directly)
- `frontend` — nginx serving the built SPA on port `80`, proxying `/api/`, `/admin/`, `/media/`, `/static/` to `backend`
- `bot` — Aiogram worker (optional profile). Start it after `TELEGRAM_BOT_TOKEN` is set:
  ```bash
  docker compose --profile bot up -d
  ```

Open `http://localhost` for the site, `http://localhost/api/docs/` for API docs and `http://localhost/admin/` for Django admin.

Docker Compose forces `DB_ENGINE=postgres` and `POSTGRES_HOST=db` regardless of local SQLite settings in `.env`.
PostgreSQL credentials and a named media volume (`media_data`) are configured in `docker-compose.yml`;
change the default passwords before any real deployment.

---

## Deploy on Vercel (frontend + Django API)

The repository root contains the Vercel files: `vercel.json`, `api/handler.py` (Django WSGI function), `requirements.txt` (Python deps for the function) and `.vercelignore`.

- `choyxona/frontend` is built with Vite and served as static files.
- Every `/api/*` request is rewritten to the Django serverless function (`api/handler.py`), so the frontend keeps using same-origin `/api` without `VITE_API_URL`.
- `core.settings.production` adds `.vercel.app` to `DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` automatically when `VERCEL` is set.

Steps:
1. Import the GitHub repository in Vercel (root directory = repository root, no framework preset needed).
2. Create a PostgreSQL database (Neon, Supabase, Vercel Postgres, etc.) and add the environment variables below in Vercel → Project → Settings → Environment Variables.
3. Run migrations once against that database from your machine (the database must be reachable from it):
   ```bash
   cd choyxona/backend
   DJANGO_SETTINGS_MODULE=core.settings.production DJANGO_SECRET_KEY=... \
   DB_ENGINE=postgres POSTGRES_DB=... POSTGRES_USER=... POSTGRES_PASSWORD=... POSTGRES_HOST=... POSTGRES_PORT=5432 \
   ../../.venv/bin/python manage.py migrate
   ```
   Optional demo data: add `python manage.py seed_demo`.
4. Deploy. The first request may take a few seconds (cold start).

Required Vercel environment variables:

| Variable | Value / note |
|----------|--------------|
| `DJANGO_SECRET_KEY` | Long random string (required) |
| `DJANGO_ALLOWED_HOSTS` | Your custom domain, comma-separated (`*.vercel.app` is added automatically) |
| `DB_ENGINE` | `postgres` |
| `DATABASE_URL` | Neon pooled connection URL (`postgresql://...?sslmode=require`); when set it replaces `POSTGRES_*` |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | Alternative to `DATABASE_URL` (use the pooled host if offered) |
| `BOT_API_KEY` | Shared secret with the bot (must match the bot environment) |
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather |
| `TELEGRAM_ADMIN_CHAT_ID` | Admin chat id that receives staff alerts |
| `TELEGRAM_NOTIFICATIONS_ENABLED` | `True` to send Telegram alerts |
| `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` | Your site origin, e.g. `https://your-app.vercel.app` |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | `True` on HTTPS |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | Optional, defaults apply |
| `VITE_API_URL` | Leave empty (same-origin `/api` rewrite) |

Railway (Telegram bot):
- Create a Railway service from this repository and set the service Root Directory to `choyxona`; `choyxona/railway.json` builds `bot/Dockerfile`.
- Add variables: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ADMIN_CHAT_ID`, `BOT_API_KEY` (same value as Vercel) and `BACKEND_API_URL=https://<your-vercel-domain>/api/bot`.
- Only one polling instance may run per bot token.

Vercel limitations:
- The Telegram bot uses long polling and cannot run as a Vercel function. Run `python -m bot.main` on a always-on host (Railway, Fly.io, VPS or the `bot` Docker Compose service) with `BACKEND_API_URL=https://<your-domain>/api/bot` and the same `TELEGRAM_BOT_TOKEN` / `BOT_API_KEY`.
- Uploaded media and SQLite are not persistent on Vercel. `MEDIA_ROOT` points to `/tmp` (writable but temporary); use object storage for user uploads.
- Django Admin (`/admin/`) and local static files are not routed on Vercel; the public site, staff dashboard and `/api/` (including `/api/docs/`) are.
- Serverless database connections are short-lived (`CONN_MAX_AGE=0`). Use a pooled PostgreSQL endpoint and keep the function region close to the database.

---

## Environment variables (`.env.example`)

| Variable | Purpose |
|----------|---------|
| `DJANGO_SECRET_KEY` | Django secret key (required in production; production settings refuse the dev default) |
| `DJANGO_DEBUG` | `True` / `False` |
| `DJANGO_SETTINGS_MODULE` | `core.settings.development` locally, `core.settings.production` in Docker |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names |
| `TIME_ZONE` | Default `Asia/Tashkent` |
| `DB_ENGINE` | `postgres` (default) or `sqlite` for local quick starts |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | PostgreSQL connection |
| `SQLITE_PATH` | Optional path for the SQLite file when `DB_ENGINE=sqlite` |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | JWT lifetimes (refresh tokens rotate and are blacklisted) |
| `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` | Comma-separated origins |
| `TELEGRAM_BOT_TOKEN` | Token from @BotFather (required to run the bot) |
| `TELEGRAM_ADMIN_CHAT_ID` | Admin Telegram chat id that also receives staff alerts when Telegram notifications are on |
| `TELEGRAM_NOTIFICATIONS_ENABLED` | `True` to mirror in-app notifications to Telegram (`sendMessage`) |
| `TELEGRAM_BOT_USERNAME` | Optional bot username shown in the UI |
| `BOT_API_KEY` | Shared secret between bot and backend (`X-Bot-Token`); must match on both sides |
| `BACKEND_API_URL` | Bot → backend base URL, e.g. `http://localhost:8000/api/bot` (`http://backend:8000/api/bot` in Docker) |
| `VITE_API_URL` | Leave empty for same-origin `/api`; set to a full URL for a separately hosted backend |
| `DEMO_PASSWORD` | Password for all `seed_demo` accounts (dev only) |
| `THROTTLE_ANON`, `THROTTLE_USER` | Optional DRF throttle rates |

Never commit a real `.env`. `.gitignore` excludes `.env`, databases, media, `node_modules` and build output.

---

## Demo data

```bash
cd backend
python manage.py seed_demo            # creates "Choyxona Navoi" and demo data if missing
python manage.py seed_demo --reset    # deletes the demo restaurant's data, then reseeds
```
Passwords are taken from `DEMO_PASSWORD` (default `Demo12345!`, development only). Accounts:

| Role | Email |
|------|-------|
| Owner | `owner@choyxona.uz` |
| Manager | `manager@choyxona.uz` |
| Waiter | `waiter@choyxona.uz` |
| Cook | `cook@choyxona.uz` |
| Cashier | `cashier@choyxona.uz` |
| Warehouse manager | `warehouse@choyxona.uz` |
| Customer | `customer@choyxona.uz` |

Seed data includes categories and dishes, ingredients and stock, recipes, tables, a few orders in
different states, payments, an expense category and expense, and approved reviews.

---

## API overview

Auth (`/api/auth/`): `register/`, `login/` (returns access + refresh), `refresh/`, `logout/` (blacklists refresh).

Main resources (all JWT-protected unless noted, list endpoints paginated with `?page=` and `?page_size=`):
- `/api/users/me/`, `profile/`, `change-password/`, `staff/` (CRUD + `role-options/`), `telegram/link-code/`, `telegram/unlink/`
- `/api/restaurants/current/` (GET public restaurant info; PATCH owner/manager), `/api/menu/categories/`, `/api/menu/items/` (public read)
- `/api/recipes/`, `/api/warehouse/ingredients/`, `/api/warehouse/movements/`
- `/api/tables/` (+ `/available/`, `/{id}/set-status/`), `/api/reservations/` (+ `/{id}/transition/`)
- `/api/orders/` (+ `/{id}/transition/`, `/{id}/add-item/`, `/{id}/items/` PUT, `/{id}/items/{item_id}/` DELETE, `/{id}/receipt/`)
- `/api/payments/`, `/api/refunds/`, `/api/expenses/`, `/api/expenses/categories/`
- `/api/reviews/` (+ `/{id}/reply/`, `/{id}/moderate/`; public read of approved reviews)
- `/api/notifications/` (+ `/{id}/read/`, `read-all/`, `unread-count/`)
- `/api/reports/dashboard/`, `/summary/`, `export/?report=summary|orders` (xlsx), `/api/audit-logs/`
- `/api/bot/...` — service endpoints for the Telegram bot (`link/`, `me/`, `restaurant/`, `menu/`, `tables/`, `orders/`, `reservations/`, `reviews/`, `admin/...`)

Errors use a consistent JSON shape: `{"detail": "...", "code": "..."}` or `{"errors": {field: [messages]}}`.

### Bot commands

Customer: `/start`, `/help`, `/link <code>`, `/menu`, `/cart`, `/clear`, `/order` (order from cart, takeaway),
`/order <id>`, `/orders`, `/cancel <id>`, `/reserve <YYYY-MM-DD> <HH:MM> <HH:MM> <guests>`,
`/reservations`, `/cancel_reservation <id>`, `/review`, `/review <order_id> <1-5> [comment]`, `/profile`, `/contact`.

Staff (backend re-checks the role on every call): `/admin`, `/orders_new`, `/reservations_new`, `/summary`, `/lowstock`,
plus inline buttons on orders (accept / reject / prepare / ready / serve / complete / cancel) and reservations
(confirm / reject / cancel / complete / no_show). All transitions call the same service layer as the REST API.

---

## Tests

```bash
# Backend (from choyxona/backend)
../.venv/bin/python -m pytest

# Backend concurrency tests against PostgreSQL (row-lock order/stock/reservation checks)
TEST_DB_ENGINE=postgres ../.venv/bin/python -m pytest tests/test_concurrency.py

# Frontend (from choyxona/frontend)
npm test

# Bot (from choyxona)
.venv/bin/python -m pytest bot/tests
```

- Backend suite: auth/RBAC, menu + warehouse stock, orders workflow + stock reserve/deduct/release + payments,
  reservations overlap prevention, reviews + reports + Excel export, bot API contract, and concurrency tests
  (concurrency tests are skipped automatically unless `TEST_DB_ENGINE=postgres`).
- Frontend suite: formatting utils, cart context, i18n, shared UI components, customer page flows with a mocked API.
- Bot suite: HTTP client (mocked transport, headers, payloads, error handling), cart, formatters, keyboards,
  handler flows for linking, menu/cart/checkout, orders, reservations, reviews and staff actions.
- Testing settings use in-memory SQLite and a fast password hasher; no external services are needed.

---

## Backup and restore (PostgreSQL)

Backup:
```bash
docker compose exec -T db pg_dump -U choyxona -d choyxona -Fc > backup/choyxona_$(date +%F).dump
```
Restore (stop backend writers first):
```bash
docker compose stop backend bot
docker compose exec -T db pg_restore -U choyxona -d choyxona --clean --if-exists < backup/choyxona_YYYY-MM-DD.dump
docker compose start backend
```
For a local PostgreSQL server use the same commands without `docker compose exec -T db`.
Uploaded media lives in `/app/media` (Docker volume `media_data`); archive it separately, e.g.
`docker run --rm -v choyxona_media_data:/data -v "$PWD":/backup alpine tar czf /backup/media.tgz -C /data .`.
With SQLite (local development only), copy `backend/db.sqlite3` while the server is stopped.

---

## Troubleshooting

- **`connection to server at "localhost" failed`** — PostgreSQL is not running or `POSTGRES_*` in `.env` is wrong.
  Start PostgreSQL, or set `DB_ENGINE=sqlite` for a quick local run.
- **`DJANGO_SECRET_KEY must be set in production`** — production settings reject the default key; set a strong
  `DJANGO_SECRET_KEY` in `.env`.
- **CORS errors in local dev** — add the frontend origin (e.g. `http://localhost:5173`) to `CORS_ALLOWED_ORIGINS`.
- **401 after login / random logout** — access token expired and refresh failed; check `JWT_*` values and that
  the system clock is correct. The client refreshes automatically and logs out on refresh failure.
- **Bot replies "Bot token is invalid" / 401** — `BOT_API_KEY` must be identical in backend and bot environments.
- **Bot says Telegram account is not linked** — generate a code in Account → Telegram and send `/link <code>`.
- **Bot does not receive messages** — check `TELEGRAM_BOT_TOKEN`; only one polling instance may run per token.
- **Frontend requests go to the wrong host** — leave `VITE_API_URL` empty (same-origin) and make sure the Vite proxy
  or nginx is serving `/api`.
- **Docker `frontend` container restarts** — check `docker compose logs frontend backend`; the frontend waits for the
  backend healthcheck (`/api/health/`), which waits for PostgreSQL.
- **`npm run build` chunk size warning** — informational; ApexCharts is large and lazy-loaded with the reports page.

---

## Production notes and limitations

- Set strong secrets: `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `BOT_API_KEY`; use HTTPS and set
  `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, and HTTPS origins in `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS`.
- Media files use local disk storage (a Docker volume); use object storage for multi-node deployments.
- The bot keeps shopping carts in memory and uses long polling; it is designed to run as a single instance.
  Webhooks and persistent carts are out of scope for this MVP.
- Notifications are stored in the database; live updates in the UI use polling/refetch, not WebSockets.
- Redis/Celery are not included: stock operations are synchronous inside database transactions, and reports are
  computed on request.
- The concurrency tests need PostgreSQL and are skipped on SQLite; run them with `TEST_DB_ENGINE=postgres` against
  a real PostgreSQL instance before production.
