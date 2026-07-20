"""
Central v1 router. Every future module (employee, crm, inventory, ...)
adds one line here — this is the only file that needs to change when a
new module's routes are wired in.
"""
from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.organization import router as organization_router
from app.api.v1.employee import router as employee_router
from app.api.v1.crm import router as crm_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.procurement import router as procurement_router
from app.api.v1.sales import router as sales_router
from app.api.v1.billing import router as billing_router
from app.api.v1.accounting import router as accounting_router
from app.api.v1.attendance import router as attendance_router
from app.api.v1.leave import router as leave_router
from app.api.v1.payroll import router as payroll_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.audit import router as audit_router
from app.api.v1.files import router as files_router
from app.api.v1.search import router as search_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(organization_router)
api_router.include_router(employee_router)
api_router.include_router(crm_router)
api_router.include_router(inventory_router)
api_router.include_router(procurement_router)
api_router.include_router(sales_router)
api_router.include_router(billing_router)
api_router.include_router(accounting_router)
api_router.include_router(attendance_router)
api_router.include_router(leave_router)
api_router.include_router(payroll_router)
api_router.include_router(notifications_router)
api_router.include_router(audit_router)
api_router.include_router(files_router)
api_router.include_router(search_router)

# Phase 6+ will add cross-cutting hardening (caching, rate limiting) rather
# than new routers.
