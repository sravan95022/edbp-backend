import uuid
from datetime import date, timedelta


def test_login_rate_limited_after_threshold(client, tenant):
    client.post("/api/v1/auth/register", json={
        "tenant_slug": tenant.slug, "email": "ratelimit@acme.com", "password": "Passw0rd!", "full_name": "U",
    })
    statuses = []
    for _ in range(13):
        r = client.post("/api/v1/auth/login", json={"tenant_slug": tenant.slug, "email": "ratelimit@acme.com", "password": "wrong"})
        statuses.append(r.status_code)
    assert 429 in statuses


def test_product_cache_populated_and_invalidated_on_update(client, auth, tenant):
    headers, _ = auth(permissions=["product:create", "product:update"])
    product_id = client.post("/api/v1/inventory/products", json={"sku": "SKU-CACHE", "name": "Cached Widget", "unit_price": 50}, headers=headers).json()["id"]

    from app.core.cache import get_cache
    cache_backend = get_cache()

    client.get(f"/api/v1/inventory/products/{product_id}", headers=headers)
    cache_key = f"{tenant.id}:products:{product_id}"
    assert cache_backend.get(cache_key) is not None

    client.patch(f"/api/v1/inventory/products/{product_id}", json={"name": "Renamed Widget"}, headers=headers)
    assert cache_backend.get(cache_key) is None  # invalidated on write

    r = client.get(f"/api/v1/inventory/products/{product_id}", headers=headers)
    assert r.json()["name"] == "Renamed Widget"  # not stale


def test_error_response_shapes(client, auth):
    headers, _ = auth(permissions=["product:create"])

    r = client.get(f"/api/v1/inventory/products/{uuid.uuid4()}", headers=headers)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "http_404"

    r = client.post("/api/v1/inventory/products", json={"sku": "X"}, headers=headers)  # missing 'name'
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_low_stock_job_detects_items_at_reorder_level(client, auth, db, tenant):
    from app.jobs.scheduler import check_low_stock
    from app.models.inventory import StockItem, Warehouse

    headers, _ = auth(permissions=["product:create"])
    product_id = client.post("/api/v1/inventory/products", json={"sku": "SKU-LOW", "name": "Low Stock Item", "unit_price": 10, "reorder_level": 100}, headers=headers).json()["id"]

    wh = Warehouse(tenant_id=tenant.id, name="LowStockWH", code="LSWH")
    db.add(wh)
    db.commit()
    db.add(StockItem(tenant_id=tenant.id, product_id=uuid.UUID(product_id), warehouse_id=wh.id, quantity_on_hand=5))
    db.commit()

    results = check_low_stock(db)
    assert any(item["product_id"] == product_id for item in results)


def test_overdue_invoice_job_flips_status(client, auth, db, tenant):
    from app.jobs.scheduler import mark_overdue_invoices
    from app.models.billing import Invoice, InvoiceStatus
    from app.models.crm import Customer

    cust = Customer(tenant_id=tenant.id, name="Overdue Test Co")
    db.add(cust)
    db.commit()
    invoice = Invoice(
        tenant_id=tenant.id, invoice_number=f"INV-OVERDUE-{uuid.uuid4().hex[:6]}", customer_id=cust.id,
        status=InvoiceStatus.SENT, issue_date=date.today() - timedelta(days=40),
        due_date=date.today() - timedelta(days=10), total_amount=500,
    )
    db.add(invoice)
    db.commit()
    invoice_id = invoice.id

    count = mark_overdue_invoices(db)
    assert count >= 1

    refreshed = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    assert refreshed.status == InvoiceStatus.OVERDUE
