from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.jobs.scheduler import start_scheduler, stop_scheduler
from app.api.v1.router import api_router

TAGS_METADATA = [
    {"name": "Auth", "description": "Registration, login, and current-user identity."},
    {"name": "Organization", "description": "Organizations and departments."},
    {"name": "Employee", "description": "Employee records and reporting hierarchy."},
    {"name": "CRM", "description": "Customers, leads, and sales opportunities."},
    {"name": "Inventory", "description": "Warehouses, products, and stock levels."},
    {"name": "Procurement", "description": "Vendors and purchase orders."},
    {"name": "Sales", "description": "Sales orders and fulfillment."},
    {"name": "Billing", "description": "Invoices and payments."},
    {"name": "Accounting", "description": "Chart of accounts and double-entry journal entries."},
    {"name": "Attendance", "description": "Employee check-in/check-out."},
    {"name": "Leave", "description": "Leave types, balances, and requests."},
    {"name": "Payroll", "description": "Salary structures and payroll runs."},
    {"name": "Notifications", "description": "In-app notification queue."},
    {"name": "Audit", "description": "Read-only audit trail of state-changing actions."},
    {"name": "Files", "description": "File upload, download, and entity attachment."},
    {"name": "Search", "description": "Cross-entity keyword search."},
    {"name": "System", "description": "Health and status checks."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description=(
        "Enterprise Digital Business Platform — Backend API.\n\n"
        "All endpoints are versioned under `/api/v1`. Breaking changes will "
        "ship as `/api/v2` rather than mutating v1 in place; additive, "
        "backward-compatible changes (new optional fields, new endpoints) "
        "land in v1 without a version bump."
    ),
    contact={"name": "Enterprise Digital Business Platform", "email": "engineering@example.com"},
    license_info={"name": "Proprietary"},
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)

register_exception_handlers(app)


@app.middleware("http")
async def add_api_version_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-API-Version"] = "v1"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["System"], summary="Health check", description="Liveness probe for load balancers/orchestrators.")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}
