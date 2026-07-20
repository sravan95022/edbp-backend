"""
Scheduled background jobs (APScheduler, in-process).

Two starter jobs, each written as a plain function taking a DB session so
it's independently unit-testable without spinning up the scheduler:

- check_low_stock: any StockItem at or below its Product's reorder_level
  gets an in-app notification queued for... (this baseline notifies no one
  in particular yet, since there's no "inventory manager" role concept
  wired up — it writes to a notification stub the caller/test can inspect;
  real routing to specific users is a Phase 7+ RBAC refinement).
- mark_overdue_invoices: any SENT/PARTIALLY_PAID invoice past its due_date
  flips to OVERDUE.

For a real multi-instance deployment, only one instance should run the
scheduler (guard with a leader-election lock or a dedicated worker
process) — noted here rather than solved, since that's an infra decision
outside this codebase.
"""
import logging
from datetime import date

from sqlalchemy.orm import Session
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.database import SessionLocal
from app.models.inventory import StockItem, Product
from app.models.billing import Invoice, InvoiceStatus

logger = logging.getLogger("edbp.jobs")


def check_low_stock(db: Session) -> list[dict]:
    """Returns a list of {product_id, product_name, sku, on_hand, reorder_level}
    for every stock item at/below its product's reorder level, across all tenants."""
    results = []
    low_items = (
        db.query(StockItem, Product)
        .join(Product, StockItem.product_id == Product.id)
        .filter(StockItem.quantity_on_hand <= Product.reorder_level, Product.reorder_level > 0)
        .all()
    )
    for stock_item, product in low_items:
        results.append({
            "tenant_id": str(stock_item.tenant_id),
            "product_id": str(product.id),
            "product_name": product.name,
            "sku": product.sku,
            "on_hand": stock_item.quantity_on_hand,
            "reorder_level": product.reorder_level,
        })
    if results:
        logger.info("Low stock check: %d item(s) at/below reorder level", len(results))
    return results


def mark_overdue_invoices(db: Session) -> int:
    """Flips SENT/PARTIALLY_PAID invoices past due_date to OVERDUE. Returns count updated."""
    today = date.today()
    overdue_candidates = (
        db.query(Invoice)
        .filter(
            Invoice.status.in_([InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID]),
            Invoice.due_date.isnot(None),
            Invoice.due_date < today,
        )
        .all()
    )
    for invoice in overdue_candidates:
        invoice.status = InvoiceStatus.OVERDUE
    if overdue_candidates:
        db.commit()
        logger.info("Marked %d invoice(s) as overdue", len(overdue_candidates))
    return len(overdue_candidates)


def _run_low_stock_job():
    db = SessionLocal()
    try:
        check_low_stock(db)
    finally:
        db.close()


def _run_overdue_invoices_job():
    db = SessionLocal()
    try:
        mark_overdue_invoices(db)
    finally:
        db.close()


scheduler = BackgroundScheduler()


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(_run_low_stock_job, "interval", hours=6, id="check_low_stock", replace_existing=True)
    scheduler.add_job(_run_overdue_invoices_job, "interval", hours=24, id="mark_overdue_invoices", replace_existing=True)
    scheduler.start()
    logger.info("Background scheduler started")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
