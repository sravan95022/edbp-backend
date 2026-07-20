from datetime import date


def test_pagination_math(client, auth):
    headers, _ = auth(permissions=["product:create"])
    for i in range(25):
        r = client.post("/api/v1/inventory/products", json={"sku": f"PG-{i:03d}", "name": f"Pager {i}", "unit_price": 10 + i}, headers=headers)
        assert r.status_code == 201

    r = client.get("/api/v1/inventory/products?search=Pager&page=1&page_size=10", headers=headers)
    page1 = r.json()
    assert page1["total"] == 25
    assert page1["total_pages"] == 3
    assert len(page1["items"]) == 10
    assert page1["has_next"] is True
    assert page1["has_previous"] is False

    r = client.get("/api/v1/inventory/products?search=Pager&page=3&page_size=10", headers=headers)
    page3 = r.json()
    assert len(page3["items"]) == 5
    assert page3["has_next"] is False
    assert page3["has_previous"] is True


def test_page_size_capped_at_200(client, auth):
    headers, _ = auth()
    r = client.get("/api/v1/inventory/products?page_size=500", headers=headers)
    assert r.status_code == 422


def test_product_filters(client, auth):
    headers, _ = auth(permissions=["product:create"])
    client.post("/api/v1/inventory/products", json={"sku": "FLT-1", "name": "Cheap Item", "unit_price": 5}, headers=headers)
    client.post("/api/v1/inventory/products", json={"sku": "FLT-2", "name": "Mid Item", "unit_price": 50}, headers=headers)
    client.post("/api/v1/inventory/products", json={"sku": "FLT-3", "name": "Pricey Item", "unit_price": 500}, headers=headers)

    r = client.get("/api/v1/inventory/products?min_price=40&max_price=60&page_size=50", headers=headers)
    names = [p["name"] for p in r.json()["items"]]
    assert "Mid Item" in names
    assert "Cheap Item" not in names
    assert "Pricey Item" not in names


def test_negative_price_rejected(client, auth):
    headers, _ = auth(permissions=["product:create"])
    r = client.post("/api/v1/inventory/products", json={"sku": "NEG", "name": "Bad", "unit_price": -5}, headers=headers)
    assert r.status_code == 422


def test_empty_line_items_rejected(client, auth):
    headers, _ = auth(permissions=["vendor:create", "warehouse:create", "purchase_order:create"])
    vendor_id = client.post("/api/v1/procurement/vendors", json={"name": "V"}, headers=headers).json()["id"]
    wh_id = client.post("/api/v1/inventory/warehouses", json={"name": "W", "code": "W1"}, headers=headers).json()["id"]

    r = client.post("/api/v1/procurement/purchase-orders", json={
        "po_number": "PO-EMPTY", "vendor_id": vendor_id, "warehouse_id": wh_id,
        "order_date": str(date.today()), "lines": [],
    }, headers=headers)
    assert r.status_code == 422


def test_journal_entry_line_must_have_exactly_one_side_set(client, auth):
    headers, _ = auth(permissions=["account:create", "journal_entry:create"])
    cash_id = client.post("/api/v1/accounting/accounts", json={"code": "1000", "name": "Cash", "type": "asset"}, headers=headers).json()["id"]

    r = client.post("/api/v1/accounting/journal-entries", json={
        "entry_number": "JE-BOTH", "entry_date": str(date.today()),
        "lines": [{"account_id": cash_id, "debit": 100, "credit": 50}],
    }, headers=headers)
    assert r.status_code == 422

    r = client.post("/api/v1/accounting/journal-entries", json={
        "entry_number": "JE-NEITHER", "entry_date": str(date.today()),
        "lines": [{"account_id": cash_id, "debit": 0, "credit": 0}],
    }, headers=headers)
    assert r.status_code == 422


def test_leave_request_end_before_start_rejected(client, auth):
    headers, _ = auth(permissions=["organization:create", "employee:create", "leave_type:create", "leave_request:create"])
    org_id = client.post("/api/v1/organizations", json={"name": "Acme", "code": "AC9"}, headers=headers).json()["id"]
    emp_id = client.post("/api/v1/employees", json={
        "organization_id": org_id, "employee_code": "EMP-DATE", "full_name": "Date Test",
        "email": "date@acme.com", "date_of_joining": str(date.today()),
    }, headers=headers).json()["id"]
    lt_id = client.post("/api/v1/leave/types", json={"name": "Casual"}, headers=headers).json()["id"]

    r = client.post("/api/v1/leave/requests", json={
        "employee_id": emp_id, "leave_type_id": lt_id, "start_date": "2026-08-15", "end_date": "2026-08-10",
    }, headers=headers)
    assert r.status_code == 422


def test_api_version_header_present(client):
    r = client.get("/health")
    assert r.headers.get("x-api-version") == "v1"
