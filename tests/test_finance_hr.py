from datetime import date, timedelta
import uuid


def test_journal_entry_balance_enforced(client, auth):
    headers, _ = auth(permissions=["account:create", "journal_entry:create", "journal_entry:post"])

    cash_id = client.post("/api/v1/accounting/accounts", json={"code": "1000", "name": "Cash", "type": "asset"}, headers=headers).json()["id"]
    rev_id = client.post("/api/v1/accounting/accounts", json={"code": "4000", "name": "Revenue", "type": "revenue"}, headers=headers).json()["id"]

    je_id = client.post("/api/v1/accounting/journal-entries", json={
        "entry_number": "JE-1", "entry_date": str(date.today()),
        "lines": [{"account_id": cash_id, "debit": 1000, "credit": 0}, {"account_id": rev_id, "debit": 0, "credit": 900}],
    }, headers=headers).json()["id"]
    r = client.post(f"/api/v1/accounting/journal-entries/{je_id}/post", headers=headers)
    assert r.status_code == 400  # unbalanced

    je2_id = client.post("/api/v1/accounting/journal-entries", json={
        "entry_number": "JE-2", "entry_date": str(date.today()),
        "lines": [{"account_id": cash_id, "debit": 1000, "credit": 0}, {"account_id": rev_id, "debit": 0, "credit": 1000}],
    }, headers=headers).json()["id"]
    r = client.post(f"/api/v1/accounting/journal-entries/{je2_id}/post", headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "posted"

    r = client.get(f"/api/v1/accounting/accounts/{cash_id}/balance", headers=headers)
    assert float(r.json()["balance"]) == 1000.0


def test_attendance_check_in_out_idempotency(client, auth, db, tenant):
    headers, _ = auth(permissions=["organization:create", "employee:create", "attendance:mark"])
    org_id = client.post("/api/v1/organizations", json={"name": "Acme", "code": "AC2"}, headers=headers).json()["id"]
    emp_id = client.post("/api/v1/employees", json={
        "organization_id": org_id, "employee_code": "EMP-ATT", "full_name": "Att Test",
        "email": "att@acme.com", "date_of_joining": str(date.today()),
    }, headers=headers).json()["id"]

    r = client.post("/api/v1/attendance/check-in", json={"employee_id": emp_id}, headers=headers)
    assert r.status_code == 201

    r = client.post("/api/v1/attendance/check-in", json={"employee_id": emp_id}, headers=headers)
    assert r.status_code == 409  # already checked in

    r = client.post("/api/v1/attendance/check-out", json={"employee_id": emp_id}, headers=headers)
    assert r.status_code == 200


def test_leave_approval_deducts_balance_and_marks_attendance(client, auth):
    headers, admin_id = auth(permissions=[
        "organization:create", "employee:create", "leave_type:create", "leave_request:create", "leave_request:approve",
    ])
    org_id = client.post("/api/v1/organizations", json={"name": "Acme", "code": "AC3"}, headers=headers).json()["id"]
    emp_id = client.post("/api/v1/employees", json={
        "organization_id": org_id, "employee_code": "EMP-LV", "full_name": "Leave Test",
        "email": "leave@acme.com", "date_of_joining": str(date.today()),
    }, headers=headers).json()["id"]
    lt_id = client.post("/api/v1/leave/types", json={"name": "Casual", "default_days_per_year": 12}, headers=headers).json()["id"]

    r = client.post("/api/v1/leave/requests", json={
        "employee_id": emp_id, "leave_type_id": lt_id, "start_date": "2026-08-10", "end_date": "2026-08-12",
    }, headers=headers)
    assert r.status_code == 201
    assert float(r.json()["days_count"]) == 3.0
    lr_id = r.json()["id"]

    r = client.post(f"/api/v1/leave/requests/{lr_id}/approve?approver_employee_id={emp_id}", headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "approved"

    r = client.get(f"/api/v1/leave/employees/{emp_id}/balances?year=2026", headers=headers)
    assert float(r.json()[0]["balance_days"]) == 9.0  # 12 - 3

    r = client.get(f"/api/v1/attendance/employees/{emp_id}?start=2026-08-01&end=2026-08-31", headers=headers)
    on_leave = [rec for rec in r.json() if rec["status"] == "on_leave"]
    assert len(on_leave) == 3

    # over-request beyond remaining balance rejected on approval
    lr2_id = client.post("/api/v1/leave/requests", json={
        "employee_id": emp_id, "leave_type_id": lt_id, "start_date": "2026-09-01", "end_date": "2026-09-15",
    }, headers=headers).json()["id"]
    r = client.post(f"/api/v1/leave/requests/{lr2_id}/approve?approver_employee_id={emp_id}", headers=headers)
    assert r.status_code == 409


def test_payroll_run_deducts_unpaid_absences(client, auth, db, tenant):
    from app.models.attendance import AttendanceRecord, AttendanceStatus

    headers, _ = auth(permissions=[
        "organization:create", "employee:create", "salary_structure:create",
        "payroll_run:create", "payroll_run:process", "payroll_run:pay",
    ])
    org_id = client.post("/api/v1/organizations", json={"name": "Acme", "code": "AC4"}, headers=headers).json()["id"]
    emp_id = client.post("/api/v1/employees", json={
        "organization_id": org_id, "employee_code": "EMP-PAY", "full_name": "Payroll Test",
        "email": "payroll@acme.com", "date_of_joining": str(date.today()),
    }, headers=headers).json()["id"]

    client.post("/api/v1/payroll/salary-structures", json={
        "employee_id": emp_id, "basic": 30000, "hra": 12000, "allowances": 3000, "effective_date": "2026-01-01",
    }, headers=headers)

    for day in (5, 6):
        db.add(AttendanceRecord(tenant_id=tenant.id, employee_id=uuid.UUID(emp_id), date=date(2026, 7, day), status=AttendanceStatus.ABSENT))
    db.commit()

    run_id = client.post("/api/v1/payroll/runs", json={"period_year": 2026, "period_month": 7}, headers=headers).json()["id"]
    r = client.post(f"/api/v1/payroll/runs/{run_id}/process", headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "processed"

    r = client.get(f"/api/v1/payroll/runs/{run_id}/payslips", headers=headers)
    payslip = r.json()[0]
    gross = 30000 + 12000 + 3000
    expected_deduction = round(gross / 31 * 2, 2)
    assert abs(float(payslip["deductions"]) - expected_deduction) < 0.5
    assert float(payslip["days_unpaid_leave"]) == 2.0

    # double-process rejected
    r = client.post(f"/api/v1/payroll/runs/{run_id}/process", headers=headers)
    assert r.status_code == 409

    r = client.post(f"/api/v1/payroll/runs/{run_id}/mark-paid", headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "paid"
