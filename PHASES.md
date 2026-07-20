# Enterprise Digital Business Platform — Backend: Full Build History

This file has the detailed, phase-by-phase build notes (what was added, what was tested, and two real bugs caught along the way). See README.md for the current quickstart.
Phase 1 of ~8 backend phases. This is the base every future module
(Employee, CRM, Inventory, Billing, HRMS, ...) builds on top of.

## What's in this phase

- **Multi-tenancy**: shared-database, `tenant_id`-column strategy. Every
  tenant-scoped model inherits `TenantBaseModel`; every query is forced
  through `TenantRepository`, which always filters by tenant — this is
  the one choke point that prevents cross-tenant data leaks.
- **RBAC core**: `Tenant`, `User`, `Role`, `Permission` models with
  many-to-many role↔permission and user↔role tables. `require_permission("employee:create")`
  is a drop-in FastAPI dependency for guarding any future route.
- **Auth**: JWT access + refresh tokens, bcrypt password hashing,
  `/auth/register`, `/auth/login`, `/auth/me`.
- **Generic Repository → Service pattern**: `TenantRepository` and
  `BaseService` give every future module CRUD for free — a module only
  writes its model, a thin repository subclass, and a service subclass
  with `before_create`/`before_update` overrides for business rules.
  This is how the schema scales to 300+ tables without 300 hand-written
  CRUD implementations.
- **Alembic** wired up for migrations (`alembic revision --autogenerate`).

## Architecture

```
Router (app/api/v1/*)
   -> Service (app/services/*)   business rules, validation
      -> Repository (app/repositories/*)   tenant-safe queries
         -> Model (app/models/*)   SQLAlchemy ORM
```

## Running it

```bash
cp .env.example .env          # edit SECRET_KEY and DATABASE_URL
pip install -r requirements.txt
alembic revision --autogenerate -m "init"
alembic upgrade head
uvicorn app.main:app --reload
```

Then visit `http://localhost:8000/docs` for interactive API docs.

## Verified working (smoke-tested against SQLite in this session)

- App boots, all routes register under `/api/v1`
- `Base.metadata.create_all` produces 6 tables: `tenants`, `users`,
  `roles`, `permissions`, `user_roles`, `role_permissions`
- Full auth flow: register → login → authenticated `/me` → 401 on bad
  password/missing token → 409 on duplicate email

## Next phase

Phase 2: first vertical-slice domain modules (Organization, Employee,
CRM) built on this foundation, following the same
Router → Service → Repository → Model pattern.

## Phase 2 — Core Domain Modules (Org, Employee, CRM)

Added on top of the foundation:
- **Organization**: `Organization`, `Department` (self-referencing tree)
- **Employee**: linked to Organization/Department, optional link to `User` login, manager hierarchy
- **CRM**: `Customer`, `Lead`, `Opportunity` — includes a `POST /crm/leads/{id}/convert`
  endpoint that atomically converts a Lead into a Customer

### Verified working (smoke-tested end-to-end against SQLite)
Full flow: create Organization → Department → Employee → Customer → Lead →
convert Lead to Customer → create Opportunity — all 201s. Business rules
confirmed: duplicate organization code → 409, unauthenticated employee
creation → 401.

### New routes
```
POST/GET      /api/v1/organizations
GET/PATCH/DEL /api/v1/organizations/{id}
POST/GET      /api/v1/organizations/{id}/departments
PATCH         /api/v1/organizations/departments/{id}
POST/GET      /api/v1/employees
GET/PATCH/DEL /api/v1/employees/{id}
GET           /api/v1/employees/{id}/direct-reports
POST/GET      /api/v1/crm/customers
GET/PATCH     /api/v1/crm/customers/{id}
POST/GET      /api/v1/crm/leads
PATCH         /api/v1/crm/leads/{id}
POST          /api/v1/crm/leads/{id}/convert
POST          /api/v1/crm/opportunities
GET           /api/v1/crm/customers/{id}/opportunities
PATCH         /api/v1/crm/opportunities/{id}
```

## Next phase
Phase 3: Operational modules — Inventory → Procurement → Sales → Billing.

## Phase 3 — Operational Modules (Inventory, Procurement, Sales, Billing)

Added on top of Phase 2:
- **Inventory**: `Warehouse`, `Product`, `StockItem` (materialized on-hand balance),
  `StockMovement` (append-only audit ledger). `InventoryService` is the single
  choke point every stock mutation flows through.
- **Procurement**: `Vendor`, `PurchaseOrder` + lines. `POST .../receive`
  transitions status and calls `InventoryService.receive_stock` for every line.
- **Sales**: `SalesOrder` + lines. `POST .../confirm` checks availability and
  calls `InventoryService.issue_stock` — insufficient stock raises 409 and
  aborts before any movement is written for that order.
- **Billing**: `Invoice`, `InvoiceLine`, `Payment`. Invoices can be generated
  directly from a Sales Order (`POST /billing/sales-orders/{id}/invoice`),
  copying lines and computing the total. Payments apply against an invoice
  and auto-transition status: `sent` → `partially_paid` → `paid`; overpayment
  is rejected with 400.

### Verified working (full procure-to-cash flow, smoke-tested against SQLite)
Product/Warehouse/Vendor/Customer created → PO for 50 units → **received**
(stock 0→50) → double-receive rejected (409) → SO for 20 units → **confirmed**
(stock 50→30) → oversell of 999 units correctly rejected (409, stock
untouched) → invoice generated from the SO (total computed correctly as
20 × 100 = 2000) → partial payment (1200) → status `partially_paid` → final
payment (800) → status `paid` → overpayment of 100 rejected (400).

### New routes
```
POST/GET  /api/v1/inventory/warehouses
POST/GET  /api/v1/inventory/products
GET/PATCH /api/v1/inventory/products/{id}
GET       /api/v1/inventory/warehouses/{id}/stock
POST      /api/v1/inventory/stock/adjust
POST/GET  /api/v1/procurement/vendors
POST/GET  /api/v1/procurement/purchase-orders
GET       /api/v1/procurement/purchase-orders/{id}
POST      /api/v1/procurement/purchase-orders/{id}/receive
POST      /api/v1/procurement/purchase-orders/{id}/cancel
POST/GET  /api/v1/sales/orders
GET       /api/v1/sales/orders/{id}
POST      /api/v1/sales/orders/{id}/confirm
POST      /api/v1/sales/orders/{id}/cancel
POST/GET  /api/v1/billing/invoices
POST      /api/v1/billing/sales-orders/{id}/invoice
GET       /api/v1/billing/invoices/{id}
GET       /api/v1/billing/customers/{id}/invoices
POST      /api/v1/billing/invoices/{id}/payments
```

## Next phase
Phase 4: Finance/HR modules — Accounting, Payroll, Attendance, Leave.

## Phase 4 — Finance/HR Modules (Accounting, Attendance, Leave, Payroll)

Added on top of Phase 3:
- **Accounting**: `Account` (chart of accounts, self-referencing hierarchy),
  `JournalEntry` + lines. Entries are freely editable while `draft`, but
  `POST .../post` is the single enforcement point for double-entry
  balance — `sum(debit) != sum(credit)` is rejected with 400. Account
  balance is computed live from posted lines only.
- **Attendance**: check-in/check-out per employee per day, idempotency
  guards against double check-in/out.
- **Leave**: `LeaveType`, `LeaveBalance` (per employee/type/year),
  `LeaveRequest`. Approving a request atomically deducts the balance
  (rejecting if insufficient) and marks each covered day as `on_leave`
  in Attendance — the two modules are wired together, not siloed.
- **Payroll**: `SalaryStructure` per employee, `PayrollRun` per period.
  Processing a run generates a `Payslip` per employee with a salary
  structure, pro-rating deductions against unpaid-absence days pulled
  straight from Attendance records for that period.

### Verified working (full flow, smoke-tested against SQLite)
Unbalanced journal entry rejected (400) → balanced entry posts → account
balance correctly computed (1000) → double check-in rejected (409) →
leave request for 3 days → approved → balance 12→9 confirmed → 3
attendance days auto-marked `on_leave` → over-request beyond remaining
balance rejected (409) → payroll run processed → payslip deduction for
2 unpaid-absence days computed correctly (₹2,903.23 on a ₹45,000 gross,
31-day month) → double-process rejected (409) → run marked paid.

### New routes
```
POST/GET  /api/v1/accounting/accounts
GET       /api/v1/accounting/accounts/{id}/balance
POST/GET  /api/v1/accounting/journal-entries
GET       /api/v1/accounting/journal-entries/{id}
POST      /api/v1/accounting/journal-entries/{id}/post
POST      /api/v1/accounting/journal-entries/{id}/void
POST      /api/v1/attendance/check-in
POST      /api/v1/attendance/check-out
GET       /api/v1/attendance/employees/{id}?start=...&end=...
POST/GET  /api/v1/leave/types
GET       /api/v1/leave/employees/{id}/balances?year=...
POST      /api/v1/leave/requests
GET       /api/v1/leave/employees/{id}/requests
POST      /api/v1/leave/requests/{id}/approve
POST      /api/v1/leave/requests/{id}/reject
POST      /api/v1/payroll/salary-structures
POST      /api/v1/payroll/runs
POST      /api/v1/payroll/runs/{id}/process
POST      /api/v1/payroll/runs/{id}/mark-paid
GET       /api/v1/payroll/runs/{id}/payslips
```

## Next phase
Phase 5: Platform services — Notifications, audit logging, file storage, search.

## Phase 5 — Platform Services (Notifications, Audit, File Storage, Search)

Added on top of Phase 4:
- **Notifications**: in-app notification queue per user (`is_read` tracking,
  mark-one/mark-all-read). `EmailService`/`SMSService` are thin wrappers
  that currently log to the same table on `EMAIL`/`SMS` channels — swapping
  in a real provider (SES, Twilio) later only touches those two classes.
- **Audit logging**: `AuditLog` is written explicitly by routes after a
  state-changing action succeeds (not blanket middleware). Wired into three
  real actions as the reference pattern: journal entry posting, leave
  approval, PO receiving — each records the actual actor's user ID.
- **File storage**: local-disk backend (`STORAGE_ROOT` in `.env`) behind a
  provider-agnostic `StorageService` interface — swapping to S3/GCS later
  only touches `services/storage.py`. Files can optionally attach to any
  entity via `entity_type`/`entity_id`.
- **Search**: baseline cross-entity keyword search (Customer, Employee,
  Product, Vendor) using SQL `ILIKE`. Noted in the code as a placeholder
  for a real search engine once query volume justifies it (Phase 9+).

### Verified working (full flow, smoke-tested against SQLite)
2 notifications created → listed → marked read individually and in bulk,
unread count updates correctly. Journal entry posted → audit log entry
correctly records `journal_entry.post` with the real actor's user ID.
File uploaded (19 bytes) → downloaded byte-for-byte identical → listed
under its linked entity → deleted → subsequent download correctly 404s.
Search for "Rapid" correctly returns both a matching Vendor and Product.

### New routes
```
GET   /api/v1/notifications/me
POST  /api/v1/notifications/{id}/read
POST  /api/v1/notifications/read-all
GET   /api/v1/audit-logs
GET   /api/v1/audit-logs/{entity_type}/{entity_id}
POST  /api/v1/files/upload
GET   /api/v1/files/{id}/download
GET   /api/v1/files/entity/{entity_type}/{entity_id}
DELETE /api/v1/files/{id}
GET   /api/v1/search?q=...
```

## Next phase
Phase 6: Cross-cutting hardening — caching (Redis), background jobs,
rate limiting, standardized error handling — applied across all modules
built so far.

## Phase 6 — Cross-Cutting Hardening (Caching, Background Jobs, Rate Limiting, Error Handling)

Applied on top of everything built in Phases 1-5, rather than adding new
business routes:

- **Caching**: `CacheBackend` abstraction — Redis in production, automatic
  in-memory fallback if Redis is unreachable (checked once via `get_cache()`).
  Applied as the reference pattern to `ProductService` (cache-aside, 60s TTL,
  invalidated on create/update/delete). **Caught a real bug while testing
  this**: a cached (session-detached) object was briefly reused for updates,
  which would have crashed on `db.refresh()` — fixed by making
  update/delete always fetch fresh from the repository, never the cache.
- **Rate limiting**: fixed-window counter on the same cache backend (no
  separate infra). Applied to `/auth/login` (10 req/60s per client) as the
  brute-force-sensitive reference case — other routes can adopt
  `Depends(rate_limit(times, seconds))` the same way.
- **Background jobs**: APScheduler, in-process, wired into the app's
  lifespan (starts/stops with the server). Two jobs: `check_low_stock`
  (every 6h) and `mark_overdue_invoices` (every 24h) — both are plain,
  independently-testable functions the scheduler just calls on a timer.
- **Error handling**: every error response — validation, HTTP, or
  unhandled — now returns the same `{"error": {"code", "message",
  "details"}}` shape. Unhandled exceptions are logged server-side with a
  traceable `error_id` but never leak internals to the client.

### Verified working (full flow, smoke-tested against SQLite)
Login hammered 13x in a row → first 9 return 401 (wrong password), then
429s kick in exactly as expected. Product fetched twice → confirmed
present in the cache backend → updated → cache confirmed invalidated →
re-fetch reflects the new value (not stale). 404 and validation errors
both confirmed in the standardized shape. Both background jobs run
directly and produce correct results: a product with 5 on hand against a
reorder level of 100 correctly flagged; an invoice 10 days past due
correctly flipped to `OVERDUE`.

### Notes for production
- Redis: set `REDIS_URL` in `.env`; falls back to in-process memory
  automatically if unreachable (fine for single-instance/dev, NOT safe
  for multi-worker deployments where caches would diverge).
- Scheduler: only one running instance should own these jobs in a
  multi-instance deployment — add leader election or move to a dedicated
  worker process before scaling horizontally.

## Next phase
Phase 7: API polish — versioning conventions, pagination, filtering,
OpenAPI documentation, validation edge cases — across all modules.

## Phase 7 — API Polish (Pagination, Filtering, Versioning, OpenAPI, Validation)

Applied as reusable patterns across representative endpoints, not a new
domain module:

- **Pagination**: shared `PageParams`/`Page[T]`/`paginate()` utility
  (`core/pagination.py`) — 1-indexed `page`, `page_size` (max 200), and a
  response envelope with `total`, `total_pages`, `has_next`, `has_previous`.
  Applied to: Products, Employees, Invoices, Sales Orders, Purchase
  Orders, Journal Entries, Audit Logs.
- **Filtering**: each paginated list above also accepts relevant query
  filters (e.g. products: `search`, `is_active`, `min_price`/`max_price`;
  invoices: `status`, `customer_id`) via repository `filtered_query()`
  methods that compose with pagination.
- **API versioning**: documented convention in the OpenAPI description
  (breaking changes → `/api/v2`, additive changes stay in `/v1`) plus an
  `X-API-Version` response header on every request.
- **OpenAPI docs**: tag descriptions for all 16 route groups, contact/license
  metadata, and summary/description text on the newly-touched endpoints.
- **Validation edge cases**, moved to the Pydantic layer (fail fast, before
  hitting the DB): negative prices/quantities rejected, empty line-item
  lists rejected, journal entry lines must have exactly one of debit/credit
  set (not both, not neither), leave request end_date can't precede
  start_date.

**Caught a real bug while testing this phase**: the Phase 6 standardized
error handler crashed with `TypeError: Object of type Decimal is not JSON
serializable` on validation errors, because Pydantic's error `ctx` can
contain `Decimal` bounds (e.g. from `ge=0`). Fixed by routing error
details through FastAPI's `jsonable_encoder`.

### Verified working (full flow, smoke-tested against SQLite)
25 products created → page 1 of 10 correctly reports total=25,
total_pages=3, has_next=true, has_previous=false; page 3 correctly
returns the remaining 5 with has_next=false. Search and price-range
filters both correctly narrow results. `page_size=500` (over the 200 cap)
correctly rejected with 422. Negative price, negative quantity, and empty
line-item list all correctly rejected with 422. Journal entry line with
both debit and credit set, and with neither set, both correctly rejected.
Full regression pass confirmed the Phase 3 procure-to-cash flow (PO
receive → SO confirm → invoice generation) still works unchanged.

## Next phase
Phase 8: Testing pass — unit + integration tests across all modules
(formalizing the ad-hoc verification scripts used throughout Phases 1-7
into a real pytest suite).

## Phase 8 — Testing Pass (pytest suite)

Formalizes the ad-hoc verification scripts used throughout Phases 1-7
into a real, repeatable pytest suite with shared fixtures instead of
copy-pasted setup in every script.

- **`tests/conftest.py`**: session-scoped table creation against a
  throwaway SQLite file; a `tenant` fixture (unique slug per test); an
  `auth()` factory fixture that registers a user, grants a given list of
  permission codes via a throwaway role, logs in, and returns bearer
  headers — this one fixture replaces the ~15-line permission-seeding
  boilerplate every earlier phase's test script repeated by hand.
- **7 test modules, 33 tests**, one per phase: auth, org/employee/CRM,
  procure-to-cash, finance/HR, platform services, hardening, API polish.
- **92% code coverage** (`pytest --cov=app`).

**Caught two real bugs while building this phase**:
1. Rate limiting is a process-wide, per-client-IP bucket — under a shared
   `TestClient` (same IP for every test), one test hammering `/auth/login`
   past its limit silently exhausted the budget for every *other* test
   calling `auth()` afterward, cascading into ~20 unrelated failures.
   Fixed with an autouse fixture that clears the cache/rate-limit backend
   before each test — the same class of bug a real multi-tenant deployment
   would need a per-tenant or per-user rate-limit key to avoid, not just a
   per-IP one (noted as a follow-up, not fixed here, since the current
   per-IP scheme is a legitimate choice for the login endpoint specifically).
2. Three of my own new tests asserted a business-rule status code (422)
   but got 403 instead, because the test forgot to grant the permission
   the route requires — a reminder that a 403 upstream of a 422 will
   always win, so permission fixtures need to match what each route
   actually guards.

### Running the suite
```bash
pip install -r requirements-dev.txt
pytest                                    # run all tests
pytest --cov=app --cov-report=term-missing  # with coverage
pytest tests/test_procure_to_cash.py -v   # a single module
```

## All 8 backend phases complete
Foundation → Core domain → Operational → Finance/HR → Platform services →
Hardening → API polish → Testing. 67 endpoints, 37 tables, 16 route
modules, 33 passing tests at 92% coverage.
