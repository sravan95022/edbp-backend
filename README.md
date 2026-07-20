# Enterprise Digital Business Platform — Backend

A multi-tenant ERP/business-platform backend built with FastAPI,
SQLAlchemy, and PostgreSQL. Covers organization/HR, CRM, inventory,
procurement, sales, billing, accounting, payroll, and platform services
(notifications, audit logging, file storage, search) behind a single
REST API, with caching, rate limiting, background jobs, and a tested
pytest suite.

Built incrementally in 8 phases (see `PHASES.md` for the detailed
build log) but this repository is the single, merged result — one app,
one database, one auth system. There is nothing left to merge; every
phase was built directly on top of the last.

## Quickstart

```bash
# 1. Install dependencies
python3 -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt   # includes runtime + test deps

# 2. Configure environment
cp .env.example .env
# edit .env: set SECRET_KEY to a real random string, and DATABASE_URL
# (defaults to a local Postgres; see "Database options" below for SQLite)

# 3. Create the database schema
alembic revision --autogenerate -m "init"
alembic upgrade head

# 4. Run it
uvicorn app.main:app --reload
```

Visit `http://localhost:8000/docs` for interactive API docs (Swagger UI),
or `http://localhost:8000/redoc` for ReDoc.

### Database options

The default `DATABASE_URL` in `.env.example` points at Postgres. For a
zero-setup local run without installing Postgres, use SQLite instead:

```bash
DATABASE_URL=sqlite:///./dev.db uvicorn app.main:app --reload
```

(Skip the `alembic upgrade head` step for SQLite in this quick-test mode —
table creation via `Base.metadata.create_all()` is simpler for a throwaway
local DB; see `tests/conftest.py` for the pattern, or just run the test
suite below which does this automatically.)

### Redis (optional)

`REDIS_URL` in `.env` is optional — if Redis isn't running, caching and
rate limiting automatically fall back to in-process memory (see
`app/core/cache.py`). Fine for local dev; for a real multi-worker
deployment, run Redis and point `REDIS_URL` at it.

## Running the tests

```bash
pytest                                        # all 33 tests
pytest --cov=app --cov-report=term-missing    # with coverage (92%)
pytest tests/test_procure_to_cash.py -v       # a single module
```

Tests run against a throwaway SQLite file and don't need Postgres or
Redis running — see `tests/conftest.py`.

## Project layout

```
app/
  main.py                 FastAPI app, lifespan, error handlers, middleware
  core/                   config, DB session, security, cache, rate limiting,
                           pagination, standardized exceptions
  models/                 SQLAlchemy ORM models, one file per module
  schemas/                Pydantic request/response schemas
  repositories/           Tenant-scoped data access (TenantRepository base)
  services/                Business logic (BaseService base)
  api/v1/                 FastAPI routers, one file per module
  jobs/                   APScheduler background jobs
alembic/                  DB migrations
tests/                    pytest suite (conftest.py has shared fixtures)
```

Every module (Employee, CRM, Inventory, ...) follows the same layered
pattern:

```
Router (app/api/v1/*)
   -> Service (app/services/*)       business rules, validation
      -> Repository (app/repositories/*)  tenant-safe queries
         -> Model (app/models/*)     SQLAlchemy ORM
```

`TenantRepository` and `BaseService` give every new module CRUD for
free — a new module is a model, a thin repository subclass, and a
service subclass with `before_create`/`before_update` overrides for
whatever business rules it needs.

## What's implemented

- **Identity & multi-tenancy**: shared-DB tenant isolation, JWT auth,
  RBAC (roles, permissions, `require_permission()` route guards)
- **Organization & HR**: organizations, departments, employees, manager
  hierarchy, attendance, leave (with balance deduction), payroll (with
  attendance-based deductions)
- **CRM**: customers, leads (with conversion), opportunities
- **Inventory & supply chain**: warehouses, products, stock ledger,
  purchase orders (receipt increases stock), sales orders (confirmation
  checks availability and issues stock), invoicing (generated from sales
  orders), payments (partial/full, auto status transitions)
- **Accounting**: chart of accounts, double-entry journal entries
  (balance enforced at posting time), account balance queries
- **Platform services**: in-app notifications (+ email/SMS abstraction),
  audit logging (wired into key state-changing actions), file storage
  (local disk behind a swappable interface), cross-entity search
- **Cross-cutting**: Redis-backed caching with in-memory fallback, rate
  limiting, APScheduler background jobs (low-stock alerts, overdue
  invoice marking), standardized error responses, pagination + filtering,
  OpenAPI documentation

**67 REST endpoints, 37 database tables, 16 route modules, 33 passing
tests at 92% coverage.**

## Known limitations / next steps

These were noted along the way rather than solved, since they're
legitimate scope boundaries for a backend-only build:

- **Scheduler in multi-instance deployments**: only one running instance
  should own the APScheduler jobs — add leader election or move to a
  dedicated worker process before scaling horizontally.
- **Rate limiting is per-IP**, which is right for the login endpoint but
  would need a per-tenant or per-user key for authenticated routes at
  higher traffic.
- **Payroll/deductions are simplified**: no statutory deduction slabs
  (PF, ESI, TDS) — that belongs in a dedicated compliance module.
- **Search is SQL `ILIKE`-based**: fine at current scale; a real search
  engine (Elasticsearch/OpenSearch) is the right upgrade once query
  volume or relevance needs grow.
- **No frontend, DevOps, or infrastructure config** — this was explicitly
  scoped as backend-only (see `PHASES.md` for how that scope was set).

See `PHASES.md` for the full build history, what was tested at each
step, and the real bugs caught along the way (cache/session mismatch,
Decimal JSON serialization, rate-limit test leakage).
