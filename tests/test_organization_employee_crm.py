from datetime import date


def test_org_department_hierarchy(client, auth):
    headers, _ = auth(permissions=["organization:create", "department:create"])

    r = client.post("/api/v1/organizations", json={"name": "Acme HQ", "code": "HQ"}, headers=headers)
    assert r.status_code == 201
    org_id = r.json()["id"]

    r = client.post(f"/api/v1/organizations/{org_id}/departments",
                     json={"organization_id": org_id, "name": "Engineering", "code": "ENG"}, headers=headers)
    assert r.status_code == 201

    # duplicate org code in the same tenant is rejected
    r = client.post("/api/v1/organizations", json={"name": "Dup", "code": "HQ"}, headers=headers)
    assert r.status_code == 409


def test_employee_crud_and_manager_hierarchy(client, auth):
    headers, _ = auth(permissions=["organization:create", "employee:create", "employee:update"])
    org_id = client.post("/api/v1/organizations", json={"name": "Acme", "code": "AC1"}, headers=headers).json()["id"]

    r = client.post("/api/v1/employees", json={
        "organization_id": org_id, "employee_code": "EMP-001", "full_name": "Manager One",
        "email": "mgr@acme.com", "date_of_joining": str(date.today()),
    }, headers=headers)
    assert r.status_code == 201
    manager_id = r.json()["id"]

    r = client.post("/api/v1/employees", json={
        "organization_id": org_id, "manager_id": manager_id, "employee_code": "EMP-002",
        "full_name": "Report One", "email": "report@acme.com", "date_of_joining": str(date.today()),
    }, headers=headers)
    assert r.status_code == 201

    r = client.get(f"/api/v1/employees/{manager_id}/direct-reports", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1

    # duplicate employee_code rejected
    r = client.post("/api/v1/employees", json={
        "organization_id": org_id, "employee_code": "EMP-001", "full_name": "Dup",
        "email": "dup@acme.com", "date_of_joining": str(date.today()),
    }, headers=headers)
    assert r.status_code == 409


def test_lead_conversion_to_customer(client, auth):
    headers, _ = auth(permissions=["lead:create", "lead:convert"])

    r = client.post("/api/v1/crm/leads", json={"full_name": "Prospect", "company_name": "Gamma Inc"}, headers=headers)
    assert r.status_code == 201
    lead_id = r.json()["id"]

    r = client.post(f"/api/v1/crm/leads/{lead_id}/convert", headers=headers)
    assert r.status_code == 200
    assert r.json()["name"] == "Gamma Inc"

    # converting again is rejected
    r = client.post(f"/api/v1/crm/leads/{lead_id}/convert", headers=headers)
    assert r.status_code == 409


def test_opportunity_requires_existing_customer(client, auth):
    headers, _ = auth(permissions=["customer:create", "opportunity:create"])
    customer_id = client.post("/api/v1/crm/customers", json={"name": "Beta Ltd"}, headers=headers).json()["id"]

    r = client.post("/api/v1/crm/opportunities", json={
        "customer_id": customer_id, "title": "Big Deal", "amount": 5000,
    }, headers=headers)
    assert r.status_code == 201

    r = client.get(f"/api/v1/crm/customers/{customer_id}/opportunities", headers=headers)
    assert len(r.json()) == 1
