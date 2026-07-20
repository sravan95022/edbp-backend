import uuid


def test_notifications_list_and_mark_read(client, auth, db, tenant):
    headers, user_id = auth()

    from app.services.notification import NotificationService
    from app.repositories.platform import NotificationRepository
    ns = NotificationService(NotificationRepository(db, tenant.id))
    ns.notify(tenant.id, uuid.UUID(user_id), "Welcome", "Your account is ready")
    ns.notify(tenant.id, uuid.UUID(user_id), "Reminder", "Payroll run is due")

    r = client.get("/api/v1/notifications/me", headers=headers)
    assert len(r.json()) == 2
    notif_id = r.json()[0]["id"]

    r = client.post(f"/api/v1/notifications/{notif_id}/read", headers=headers)
    assert r.json()["is_read"] is True

    r = client.get("/api/v1/notifications/me?unread_only=true", headers=headers)
    assert len(r.json()) == 1

    r = client.post("/api/v1/notifications/read-all", headers=headers)
    assert r.json()["marked_read"] == 1


def test_audit_log_written_on_journal_entry_post(client, auth):
    from datetime import date
    headers, user_id = auth(permissions=["account:create", "journal_entry:create", "journal_entry:post", "audit_log:view"])

    cash_id = client.post("/api/v1/accounting/accounts", json={"code": "1000", "name": "Cash", "type": "asset"}, headers=headers).json()["id"]
    rev_id = client.post("/api/v1/accounting/accounts", json={"code": "4000", "name": "Rev", "type": "revenue"}, headers=headers).json()["id"]
    je_id = client.post("/api/v1/accounting/journal-entries", json={
        "entry_number": "JE-AUDIT", "entry_date": str(date.today()),
        "lines": [{"account_id": cash_id, "debit": 500, "credit": 0}, {"account_id": rev_id, "debit": 0, "credit": 500}],
    }, headers=headers).json()["id"]
    client.post(f"/api/v1/accounting/journal-entries/{je_id}/post", headers=headers)

    r = client.get(f"/api/v1/audit-logs/JournalEntry/{je_id}", headers=headers)
    assert len(r.json()) == 1
    assert r.json()[0]["action"] == "journal_entry.post"
    assert r.json()[0]["actor_user_id"] == user_id


def test_file_upload_download_delete(client, auth):
    headers, _ = auth(permissions=["file:upload", "file:delete"])

    files = {"file": ("test.txt", b"hello world backend", "text/plain")}
    r = client.post("/api/v1/files/upload", data={}, files=files, headers=headers)
    assert r.status_code == 201
    assert r.json()["size_bytes"] == len(b"hello world backend")
    file_id = r.json()["id"]

    r = client.get(f"/api/v1/files/{file_id}/download", headers=headers)
    assert r.content == b"hello world backend"

    r = client.delete(f"/api/v1/files/{file_id}", headers=headers)
    assert r.status_code == 204

    r = client.get(f"/api/v1/files/{file_id}/download", headers=headers)
    assert r.status_code == 404


def test_search_across_entities(client, auth):
    headers, _ = auth(permissions=["vendor:create", "product:create"])
    client.post("/api/v1/procurement/vendors", json={"name": "Rapid Supplies"}, headers=headers)
    client.post("/api/v1/inventory/products", json={"sku": "SKU-RAP", "name": "Rapid Widget", "unit_price": 10}, headers=headers)

    r = client.get("/api/v1/search?q=Rapid", headers=headers)
    types_found = {item["entity_type"] for item in r.json()["results"]}
    assert "Vendor" in types_found
    assert "Product" in types_found
