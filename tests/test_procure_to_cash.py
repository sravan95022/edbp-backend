from datetime import date


def _setup_base(client, headers):
    wh_id = client.post("/api/v1/inventory/warehouses", json={"name": "Main", "code": "WH1"}, headers=headers).json()["id"]
    product_id = client.post("/api/v1/inventory/products", json={"sku": "SKU-1", "name": "Widget", "unit_price": 100}, headers=headers).json()["id"]
    vendor_id = client.post("/api/v1/procurement/vendors", json={"name": "Supplier Co"}, headers=headers).json()["id"]
    customer_id = client.post("/api/v1/crm/customers", json={"name": "Beta Ltd"}, headers=headers).json()["id"]
    return wh_id, product_id, vendor_id, customer_id


PERMS = [
    "warehouse:create", "product:create", "vendor:create", "customer:create",
    "purchase_order:create", "purchase_order:receive",
    "sales_order:create", "sales_order:confirm",
    "invoice:create", "payment:create",
]


def test_po_receive_increases_stock(client, auth):
    headers, _ = auth(permissions=PERMS)
    wh_id, product_id, vendor_id, _ = _setup_base(client, headers)

    r = client.post("/api/v1/procurement/purchase-orders", json={
        "po_number": "PO-1", "vendor_id": vendor_id, "warehouse_id": wh_id, "order_date": str(date.today()),
        "lines": [{"product_id": product_id, "quantity": 50, "unit_price": 80}],
    }, headers=headers)
    assert r.status_code == 201
    po_id = r.json()["id"]

    r = client.post(f"/api/v1/procurement/purchase-orders/{po_id}/receive", headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "received"

    r = client.get(f"/api/v1/inventory/warehouses/{wh_id}/stock", headers=headers)
    assert r.json()[0]["quantity_on_hand"] == 50

    # double receive rejected
    r = client.post(f"/api/v1/procurement/purchase-orders/{po_id}/receive", headers=headers)
    assert r.status_code == 409


def test_so_confirm_decrements_stock_and_blocks_oversell(client, auth):
    headers, _ = auth(permissions=PERMS)
    wh_id, product_id, vendor_id, customer_id = _setup_base(client, headers)

    po_id = client.post("/api/v1/procurement/purchase-orders", json={
        "po_number": "PO-2", "vendor_id": vendor_id, "warehouse_id": wh_id, "order_date": str(date.today()),
        "lines": [{"product_id": product_id, "quantity": 50, "unit_price": 80}],
    }, headers=headers).json()["id"]
    client.post(f"/api/v1/procurement/purchase-orders/{po_id}/receive", headers=headers)

    so_id = client.post("/api/v1/sales/orders", json={
        "so_number": "SO-1", "customer_id": customer_id, "warehouse_id": wh_id, "order_date": str(date.today()),
        "lines": [{"product_id": product_id, "quantity": 20, "unit_price": 100}],
    }, headers=headers).json()["id"]

    r = client.post(f"/api/v1/sales/orders/{so_id}/confirm", headers=headers)
    assert r.status_code == 200

    r = client.get(f"/api/v1/inventory/warehouses/{wh_id}/stock", headers=headers)
    assert r.json()[0]["quantity_on_hand"] == 30

    # oversell rejected, stock untouched
    so2_id = client.post("/api/v1/sales/orders", json={
        "so_number": "SO-2", "customer_id": customer_id, "warehouse_id": wh_id, "order_date": str(date.today()),
        "lines": [{"product_id": product_id, "quantity": 999, "unit_price": 100}],
    }, headers=headers).json()["id"]
    r = client.post(f"/api/v1/sales/orders/{so2_id}/confirm", headers=headers)
    assert r.status_code == 409

    r = client.get(f"/api/v1/inventory/warehouses/{wh_id}/stock", headers=headers)
    assert r.json()[0]["quantity_on_hand"] == 30


def test_invoice_from_sales_order_and_payment_lifecycle(client, auth):
    headers, _ = auth(permissions=PERMS)
    wh_id, product_id, vendor_id, customer_id = _setup_base(client, headers)

    po_id = client.post("/api/v1/procurement/purchase-orders", json={
        "po_number": "PO-3", "vendor_id": vendor_id, "warehouse_id": wh_id, "order_date": str(date.today()),
        "lines": [{"product_id": product_id, "quantity": 50, "unit_price": 80}],
    }, headers=headers).json()["id"]
    client.post(f"/api/v1/procurement/purchase-orders/{po_id}/receive", headers=headers)

    so_id = client.post("/api/v1/sales/orders", json={
        "so_number": "SO-3", "customer_id": customer_id, "warehouse_id": wh_id, "order_date": str(date.today()),
        "lines": [{"product_id": product_id, "quantity": 20, "unit_price": 100}],
    }, headers=headers).json()["id"]
    client.post(f"/api/v1/sales/orders/{so_id}/confirm", headers=headers)

    r = client.post(f"/api/v1/billing/sales-orders/{so_id}/invoice",
                     json={"invoice_number": "INV-1", "issue_date": str(date.today())}, headers=headers)
    assert r.status_code == 201
    invoice_id = r.json()["id"]
    assert float(r.json()["total_amount"]) == 2000.0

    r = client.post(f"/api/v1/billing/invoices/{invoice_id}/payments",
                     json={"amount": 1200, "payment_date": str(date.today()), "method": "bank_transfer"}, headers=headers)
    assert r.status_code == 201

    r = client.get(f"/api/v1/billing/invoices/{invoice_id}", headers=headers)
    assert r.json()["status"] == "partially_paid"

    r = client.post(f"/api/v1/billing/invoices/{invoice_id}/payments",
                     json={"amount": 800, "payment_date": str(date.today()), "method": "upi"}, headers=headers)
    assert r.status_code == 201
    r = client.get(f"/api/v1/billing/invoices/{invoice_id}", headers=headers)
    assert r.json()["status"] == "paid"

    # overpayment rejected
    r = client.post(f"/api/v1/billing/invoices/{invoice_id}/payments",
                     json={"amount": 100, "payment_date": str(date.today()), "method": "cash"}, headers=headers)
    assert r.status_code == 400
