import uuid


def test_register_login_and_me(client, tenant):
    r = client.post("/api/v1/auth/register", json={
        "tenant_slug": tenant.slug, "email": "sravan@acme.com", "password": "Passw0rd!", "full_name": "Sravan",
    })
    assert r.status_code == 201
    assert r.json()["email"] == "sravan@acme.com"

    r = client.post("/api/v1/auth/login", json={
        "tenant_slug": tenant.slug, "email": "sravan@acme.com", "password": "Passw0rd!",
    })
    assert r.status_code == 200
    token = r.json()["access_token"]

    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "sravan@acme.com"


def test_login_wrong_password_rejected(client, tenant):
    client.post("/api/v1/auth/register", json={
        "tenant_slug": tenant.slug, "email": "u1@acme.com", "password": "Passw0rd!", "full_name": "U",
    })
    r = client.post("/api/v1/auth/login", json={
        "tenant_slug": tenant.slug, "email": "u1@acme.com", "password": "wrong",
    })
    assert r.status_code == 401


def test_me_without_token_rejected(client):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_duplicate_email_rejected(client, tenant):
    payload = {"tenant_slug": tenant.slug, "email": "dup@acme.com", "password": "Passw0rd!", "full_name": "U"}
    r1 = client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 201
    r2 = client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 409


def test_register_unknown_tenant_rejected(client):
    r = client.post("/api/v1/auth/register", json={
        "tenant_slug": "does-not-exist", "email": "x@x.com", "password": "Passw0rd!", "full_name": "X",
    })
    assert r.status_code == 404
