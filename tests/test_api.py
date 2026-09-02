from decimal import Decimal
from io import BytesIO

from fastapi.testclient import TestClient


def _create_client(client: TestClient, **overrides) -> dict:
    payload = {
        "full_name": "Ivan Ivanov",
        "age": 35,
        "income": "100000.00",
        "current_load": "10000.00",
        "credit_rating": 700,
    }
    payload.update(overrides)
    response = client.post("/clients", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _products(client: TestClient) -> dict[str, dict]:
    response = client.get("/products")
    assert response.status_code == 200
    return {p["code"]: p for p in response.json()}


def _offer_snapshot(product: dict, **overrides) -> dict:
    snap = {
        "offer_id": f"test-{product['code']}-1",
        "title": f"Test offer {product['code']}",
        "lender_kind": "mfo" if product["product_type"] == "LOAN" else "bank",
        "lender_id": "zaimer" if product["product_type"] == "LOAN" else "sber",
        "lender_name": "Test Lender",
        "rate_from": product["min_annual_rate"],
        "rate_to": product["max_annual_rate"],
        "amount_from": product["min_amount"],
        "amount_to": product["max_amount"],
        "term_from": product["min_term"],
        "term_to": product["max_term"],
        "term_unit": product["term_unit"],
        "note": "test note",
        "badge": None,
        "product_code": product["code"],
        "product_type": product["product_type"],
        "product_name": product["name"],
        "product_description": f"{product['min_amount']} – {product['max_amount']}",
        "product_min_amount": product["min_amount"],
        "product_max_amount": product["max_amount"],
        "product_min_term": product["min_term"],
        "product_max_term": product["max_term"],
        "product_term_unit": product["term_unit"],
        "product_min_annual_rate": product["min_annual_rate"],
        "product_max_annual_rate": product["max_annual_rate"],
    }
    snap.update(overrides)
    return snap


def _app_payload(product: dict, client_id: str, **overrides) -> dict:
    payload = {
        "client_id": client_id,
        "product_id": product["id"],
        "amount": product["min_amount"],
        "term": product["min_term"],
        "offer_snapshot": _offer_snapshot(product),
    }
    payload.update(overrides)
    return payload


def _register_user(client: TestClient, **overrides) -> dict:
    payload = {
        "email": "user@example.com",
        "full_name": "Ivan Ivanov",
        "age": 35,
        "income": "100000.00",
        "obligations": "10000.00",
    }
    payload.update(overrides)
    response = client.post("/users/register", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _submit_and_drain(client: TestClient, application_id: str) -> dict:
    submit = client.post(f"/applications/{application_id}/submit")
    assert submit.status_code == 200, submit.text
    assert submit.json()["status"] == "SUBMITTED"
    drained = client.post(f"/applications/{application_id}/conveyor/drain")
    assert drained.status_code == 200, drained.text
    return drained.json()


def _disburse(client: TestClient, application_id: str) -> dict:
    resp = client.post(f"/applications/{application_id}/disburse")
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "DEPOSIT_LOAN"
    return resp.json()


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_user_register_login_recover(client: TestClient) -> None:
    registered = _register_user(client, email="Alice@Example.COM")
    user = registered["user"]
    secret_code = registered["secret_code"]
    assert user["email"] == "alice@example.com"
    assert user["full_name"] == "Ivan Ivanov"
    assert user["age"] == 35
    assert user["income"] == "100000.00"
    assert user["obligations"] == "10000.00"
    assert user["balance"] == "0.00"
    assert user["payment_balance"] == "0.00"
    assert user["client_id"] == registered["client_id"]
    assert len(secret_code) == 8
    assert all(ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" for ch in secret_code)

    got = client.get(f"/users/{user['id']}")
    assert got.status_code == 200
    assert got.json()["id"] == user["id"]
    assert got.json()["client_id"] == registered["client_id"]

    client_resp = client.get(f"/clients/{registered['client_id']}")
    assert client_resp.status_code == 200
    assert client_resp.json()["credit_rating"] == 700
    assert client_resp.json()["current_load"] == "10000.00"

    login = client.post(
        "/users/login",
        json={"email": "alice@example.com", "secret_code": secret_code},
    )
    assert login.status_code == 200, login.text
    assert login.json()["user"]["id"] == user["id"]
    assert "secret_code" not in login.json()

    bad_login = client.post(
        "/users/login",
        json={"email": "alice@example.com", "secret_code": "WRONG123"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "invalid_credentials"

    recover = client.post("/users/recover", json={"email": "alice@example.com"})
    assert recover.status_code == 200, recover.text
    new_code = recover.json()["secret_code"]
    assert new_code != secret_code
    assert recover.json()["user"]["id"] == user["id"]

    old_login = client.post(
        "/users/login",
        json={"email": "alice@example.com", "secret_code": secret_code},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/users/login",
        json={"email": "alice@example.com", "secret_code": new_code},
    )
    assert new_login.status_code == 200


def test_user_register_duplicate_email(client: TestClient) -> None:
    _register_user(client, email="dup@example.com")
    again = client.post(
        "/users/register",
        json={
            "email": "DUP@example.com",
            "full_name": "Petr Petrov",
            "age": 40,
            "income": "80000.00",
            "obligations": "0.00",
        },
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "email_already_registered"


def test_user_recover_not_found(client: TestClient) -> None:
    response = client.post("/users/recover", json={"email": "missing@example.com"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "user_not_found"


def test_products_seeded(client: TestClient) -> None:
    products = _products(client)
    assert "CONSUMER_CREDIT" in products
    assert "MICRO_LOAN" in products
    assert "CREDIT_CARD" in products
    assert "IPOTEKA" in products
    assert "AUTOCREDIT" in products
    assert products["CONSUMER_CREDIT"]["min_annual_rate"] == "20.0000"
    assert products["MICRO_LOAN"]["max_term"] == 60
    assert products["CREDIT_CARD"]["min_term"] == 240
    assert products["CREDIT_CARD"]["max_term"] == 240
    assert products["IPOTEKA"]["max_amount"] == "30000000.00"
    assert products["AUTOCREDIT"]["product_type"] == "AUTOCREDIT"
    assert products["AUTOCREDIT"]["min_amount"] == "250000.00"
    assert products["AUTOCREDIT"]["max_amount"] == "8000000.00"
    assert products["AUTOCREDIT"]["min_term"] == 12
    assert products["AUTOCREDIT"]["max_term"] == 96
    assert products["AUTOCREDIT"]["min_annual_rate"] == "10.0000"
    assert products["AUTOCREDIT"]["max_annual_rate"] == "25.0000"


def test_autocredit_create_persists_car_fields(client: TestClient) -> None:
    person = _create_client(client)
    autocredit = _products(client)["AUTOCREDIT"]

    app_resp = client.post(
        "/applications",
        json=_app_payload(
            autocredit,
            person["id"],
            amount="500000.00",
            term=36,
            car_condition="USED",
            insurance_osago=True,
            insurance_kasko=False,
        ),
    )
    assert app_resp.status_code == 201, app_resp.text
    body = app_resp.json()
    assert body["car_condition"] == "USED"
    assert body["insurance_osago"] is True
    assert body["insurance_kasko"] is False
    assert body["amount"] == "500000.00"
    assert body["grace_period"] is None
    assert body["property_amount"] is None
    assert body["offer_snapshot"]["offer_id"] == "test-AUTOCREDIT-1"
    assert body["offer_snapshot"]["title"] == "Test offer AUTOCREDIT"


def _ipoteka_create_payload(product: dict, person_id: str, **overrides) -> dict:
    base = {
        "amount": "1000000.00",
        "term": 120,
        "property_amount": "1500000.00",
        "down_payment": "500000.00",
        "property_kind": "SECONDARY",
    }
    base.update(overrides)
    return _app_payload(product, person_id, **base)


def test_ipoteka_create_computes_amount_from_property(client: TestClient) -> None:
    person = _create_client(client, income="150000.00", current_load="10000.00")
    ipoteka = _products(client)["IPOTEKA"]

    app_resp = client.post(
        "/applications",
        json=_ipoteka_create_payload(
            ipoteka,
            person["id"],
            amount="1.00",
            property_amount="2000000.00",
            down_payment="750000.00",
            property_kind="NEWBUILD",
        ),
    )
    assert app_resp.status_code == 201, app_resp.text
    body = app_resp.json()
    assert body["amount"] == "1250000.00"
    assert body["property_amount"] == "2000000.00"
    assert body["down_payment"] == "750000.00"
    assert body["property_kind"] == "NEWBUILD"



def test_credit_approve_creates_contract_and_schedule(client: TestClient) -> None:
    person = _create_client(client)
    credit = _products(client)["CONSUMER_CREDIT"]

    app_resp = client.post(
        "/applications",
        json=_app_payload(credit, person["id"], amount="100000.00", term=12),
    )
    assert app_resp.status_code == 201, app_resp.text
    application_id = app_resp.json()["id"]

    body = _submit_and_drain(client, application_id)
    assert body["status"] == "APPROVED"
    assert body["annual_rate"] is not None
    rate = Decimal(body["annual_rate"])
    assert Decimal("20") <= rate <= Decimal("28")
    assert client.get(f"/applications/{application_id}/contract").status_code == 404

    _disburse(client, application_id)
    contract = client.get(f"/applications/{application_id}/contract")
    assert contract.status_code == 200, contract.text
    contract_id = contract.json()["id"]

    schedule = client.get(f"/contracts/{contract_id}/schedule")
    assert schedule.status_code == 200
    items = schedule.json()
    assert len(items) == 12
    assert items[-1]["remaining_balance"] == "0.00"


def test_loan_reject_low_income(client: TestClient) -> None:
    person = _create_client(client, income="15000.00", current_load="1000.00")
    loan = _products(client)["MICRO_LOAN"]

    app_resp = client.post(
        "/applications",
        json=_app_payload(loan, person["id"], amount="5000.00", term=14),
    )
    assert app_resp.status_code == 201
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "REJECTED"
    assert "loan_income_below_20000" in body["decision_reasons"]


def test_reject_age(client: TestClient) -> None:
    person = _create_client(client, age=18)
    credit = _products(client)["CONSUMER_CREDIT"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(credit, person["id"], amount="50000.00", term=12),
    )
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "REJECTED"
    assert "age_out_of_range" in body["decision_reasons"]


def test_payment_flow_closes_short_loan(client: TestClient) -> None:
    person = _create_client(
        client,
        income="100000.00",
        current_load="0.00",
    )
    loan = _products(client)["MICRO_LOAN"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(loan, person["id"], amount="2000.00", term=7),
    )
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "APPROVED", body
    application_id = app_resp.json()["id"]
    _disburse(client, application_id)

    contract_id = client.get(f"/applications/{application_id}/contract").json()["id"]
    schedule = client.get(f"/contracts/{contract_id}/schedule").json()

    for item in schedule:
        due = Decimal(item["payment_amount"]) - Decimal(item["paid_amount"])
        pay = client.post(
            f"/contracts/{contract_id}/payments",
            json={"amount": str(due)},
        )
        assert pay.status_code == 201, pay.text

    contract = client.get(f"/contracts/{contract_id}").json()
    assert contract["status"] == "CLOSED"


def test_ipoteka_pending_documents_then_confirm(client: TestClient) -> None:
    person = _create_client(client, income="150000.00", current_load="10000.00")
    ipoteka = _products(client)["IPOTEKA"]

    app_resp = client.post(
        "/applications",
        json=_ipoteka_create_payload(ipoteka, person["id"]),
    )
    assert app_resp.status_code == 201, app_resp.text
    application_id = app_resp.json()["id"]

    body = _submit_and_drain(client, application_id)
    assert body["status"] == "PENDING_DOCUMENTS"
    assert body["documents_due_at"] is not None
    assert body["documents_provided"] is False
    assert client.get(f"/applications/{application_id}/contract").status_code == 404

    confirm = client.post(f"/applications/{application_id}/documents/confirm")
    assert confirm.status_code == 200, confirm.text
    assert confirm.json()["status"] == "APPROVED"
    assert confirm.json()["documents_provided"] is True
    assert client.get(f"/applications/{application_id}/contract").status_code == 404
    _disburse(client, application_id)
    assert client.get(f"/applications/{application_id}/contract").status_code == 200


def test_ipoteka_decline_documents(client: TestClient) -> None:
    person = _create_client(client, income="150000.00", current_load="10000.00")
    ipoteka = _products(client)["IPOTEKA"]
    app_resp = client.post(
        "/applications",
        json=_ipoteka_create_payload(ipoteka, person["id"]),
    )
    application_id = app_resp.json()["id"]
    assert _submit_and_drain(client, application_id)["status"] == "PENDING_DOCUMENTS"

    decline = client.post(f"/applications/{application_id}/documents/decline")
    assert decline.status_code == 200
    body = decline.json()
    assert body["status"] == "REJECTED"
    assert "documents_declined" in body["decision_reasons"]
    assert client.get(f"/applications/{application_id}/contract").status_code == 404


def test_ipoteka_reject_low_income(client: TestClient) -> None:
    person = _create_client(client, income="80000.00", current_load="5000.00")
    ipoteka = _products(client)["IPOTEKA"]
    app_resp = client.post(
        "/applications",
        json=_ipoteka_create_payload(ipoteka, person["id"]),
    )
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "REJECTED"
    assert "ipoteka_income_below_100000" in body["decision_reasons"]


def test_ipoteka_documents_ttl_expired(client: TestClient, db_session) -> None:
    from src.application.models import ApplicationModel

    person = _create_client(client, income="150000.00", current_load="10000.00")
    ipoteka = _products(client)["IPOTEKA"]
    app_resp = client.post(
        "/applications",
        json=_ipoteka_create_payload(ipoteka, person["id"]),
    )
    application_id = app_resp.json()["id"]
    assert _submit_and_drain(client, application_id)["status"] == "PENDING_DOCUMENTS"

    row = db_session.get(ApplicationModel, application_id)
    assert row is not None
    row.documents_due_at = "2000-01-01T00:00:00+00:00"
    db_session.commit()

    got = client.get(f"/applications/{application_id}")
    assert got.status_code == 200
    body = got.json()
    assert body["status"] == "REJECTED"
    assert "documents_ttl_expired" in body["decision_reasons"]


def test_conveyor_stages_and_age_edge_work_proof(client: TestClient) -> None:
    person = _create_client(client, age=21, income="100000.00", current_load="10000.00")
    credit = _products(client)["CONSUMER_CREDIT"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(credit, person["id"], amount="50000.00", term=12),
    )
    application_id = app_resp.json()["id"]
    submit = client.post(f"/applications/{application_id}/submit")
    assert submit.json()["status"] == "SUBMITTED"

    step1 = client.post(f"/applications/{application_id}/conveyor/advance")
    assert step1.json()["status"] == "IN_CHECK"
    step2 = client.post(f"/applications/{application_id}/conveyor/advance")
    assert step2.json()["status"] == "SCORING"
    step3 = client.post(f"/applications/{application_id}/conveyor/advance")
    body = step3.json()
    assert body["status"] == "CLARIFICATION"
    assert body["clarification_type"] == "WORK_PROOF"
    assert body["clarification_message"]

    files = client.post(
        f"/applications/{application_id}/clarification/files",
        data={"role": "work_proof"},
        files={
            "file": ("job.pdf", BytesIO(b"%PDF-1.4 fake"), "application/pdf"),
        },
    )
    assert files.status_code == 200, files.text
    assert files.json()["status"] == "SCORING"

    final = client.post(f"/applications/{application_id}/conveyor/drain")
    assert final.json()["status"] == "APPROVED"


def test_loan_income_edge_ndfl(client: TestClient) -> None:
    person = _create_client(client, income="22000.00", current_load="1000.00")
    loan = _products(client)["MICRO_LOAN"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(loan, person["id"], amount="5000.00", term=14),
    )
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "CLARIFICATION"
    assert body["clarification_type"] == "NDFL_2"

    bad = client.post(
        f"/applications/{body['id']}/clarification/files",
        data={"role": "ndfl"},
        files={"file": ("x.png", BytesIO(b"png"), "image/png")},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "invalid_file_type"

    ok = client.post(
        f"/applications/{body['id']}/clarification/files",
        data={"role": "ndfl"},
        files={"file": ("ndfl.pdf", BytesIO(b"%PDF"), "application/pdf")},
    )
    assert ok.status_code == 200
    final = client.post(f"/applications/{body['id']}/conveyor/drain")
    assert final.json()["status"] == "APPROVED"


def test_obligations_edge_form(client: TestClient) -> None:
    person = _create_client(client, income="100000.00", current_load="60000.00")
    credit = _products(client)["CONSUMER_CREDIT"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(credit, person["id"], amount="10000.00", term=12),
    )
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "CLARIFICATION"
    assert body["clarification_type"] == "OBLIGATIONS"

    clar = client.post(
        f"/applications/{body['id']}/clarification/obligations",
        json={"monthly_payments": "60000.00", "obligations_count": 2},
    )
    assert clar.status_code == 200, clar.text
    assert clar.json()["status"] == "SCORING"
    final = client.post(f"/applications/{body['id']}/conveyor/drain")
    assert final.json()["status"] == "APPROVED"



def test_approve_increases_client_current_load(client: TestClient) -> None:
    person = _create_client(client, income="100000.00", current_load="10000.00")
    credit = _products(client)["CONSUMER_CREDIT"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(credit, person["id"], amount="100000.00", term=12),
    )
    assert app_resp.status_code == 201
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "APPROVED"
    assert body["future_monthly"] is not None

    before = client.get(f"/clients/{person['id']}")
    assert before.status_code == 200
    assert Decimal(before.json()["current_load"]) == Decimal("10000.00")

    _disburse(client, app_resp.json()["id"])
    client_resp = client.get(f"/clients/{person['id']}")
    assert client_resp.status_code == 200
    expected = Decimal("10000.00") + Decimal(body["future_monthly"])
    assert Decimal(client_resp.json()["current_load"]) == expected


def test_disburse_credits_user_balance_and_refuse(client: TestClient) -> None:
    registered = _register_user(client, email="disburse@example.com")
    user = registered["user"]
    credit = _products(client)["CONSUMER_CREDIT"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(credit, registered["client_id"], amount="50000.00", term=12),
    )
    application_id = app_resp.json()["id"]
    assert _submit_and_drain(client, application_id)["status"] == "APPROVED"

    top_up = client.post(
        f"/users/{user['id']}/payment-balance/top-up",
        json={"amount": "1000.00"},
    )
    assert top_up.status_code == 200
    assert top_up.json()["payment_balance"] == "1000.00"

    disbursed = _disburse(client, application_id)
    assert disbursed["status"] == "DEPOSIT_LOAN"
    got = client.get(f"/users/{user['id']}")
    assert got.json()["balance"] == "50000.00"
    assert got.json()["payment_balance"] == "1000.00"

    registered2 = _register_user(client, email="refuse@example.com")
    app2 = client.post(
        "/applications",
        json=_app_payload(credit, registered2["client_id"], amount="40000.00", term=12),
    )
    refuse_id = app2.json()["id"]
    assert _submit_and_drain(client, refuse_id)["status"] == "APPROVED"
    refused = client.post(f"/applications/{refuse_id}/refuse")
    assert refused.status_code == 200
    assert refused.json()["status"] == "REJECTED_BY_USER"
    assert client.get(f"/applications/{refuse_id}/contract").status_code == 404
    assert client.get(f"/users/{registered2['user']['id']}").json()["balance"] == "0.00"


def test_list_user_applications(client: TestClient) -> None:
    registered = _register_user(client, email="apps@example.com")
    user = registered["user"]
    credit = _products(client)["CONSUMER_CREDIT"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(credit, registered["client_id"], amount="50000.00", term=12),
    )
    assert app_resp.status_code == 201
    listed = client.get(f"/users/{user['id']}/applications")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["id"] == app_resp.json()["id"]


def test_micro_loan_future_monthly_is_total_repayment_not_x30(client: TestClient) -> None:
    """DAY loans: one balloon with simple interest; load = that total (not ×30)."""
    person = _create_client(client, income="100000.00", current_load="0.00")
    loan = _products(client)["MICRO_LOAN"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(loan, person["id"], amount="20000.00", term=7),
    )
    assert app_resp.status_code == 201, app_resp.text
    body = _submit_and_drain(client, app_resp.json()["id"])
    assert body["status"] == "APPROVED", body
    future = Decimal(body["future_monthly"])
    # 20k + simple interest 7 days @ rate — not ~89k
    assert future < Decimal("30000.00"), future
    assert future > Decimal("20000.00"), future

    _disburse(client, app_resp.json()["id"])
    contract_id = client.get(f"/applications/{app_resp.json()['id']}/contract").json()["id"]
    schedule = client.get(f"/contracts/{contract_id}/schedule").json()
    assert len(schedule) == 1, schedule
    total = Decimal(schedule[0]["payment_amount"])
    assert abs(future - total) <= Decimal("0.05")


def test_day_loan_early_repayment_interest_then_principal(client: TestClient) -> None:
    registered = _register_user(
        client,
        email="early@example.com",
        income="100000.00",
        obligations="0.00",
    )
    user = registered["user"]
    loan = _products(client)["MICRO_LOAN"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(loan, registered["client_id"], amount="20000.00", term=7),
    )
    application_id = app_resp.json()["id"]
    assert _submit_and_drain(client, application_id)["status"] == "APPROVED"
    _disburse(client, application_id)
    contract_id = client.get(f"/applications/{application_id}/contract").json()["id"]
    schedule = client.get(f"/contracts/{contract_id}/schedule").json()
    assert len(schedule) == 1

    from datetime import date, timedelta

    as_of = date.today() + timedelta(days=3)
    quote = client.get(
        f"/contracts/{contract_id}/early-repayment/quote",
        params={"as_of": as_of.isoformat()},
    )
    assert quote.status_code == 200, quote.text
    q = quote.json()
    assert Decimal(q["unpaid_interest"]) > 0
    assert Decimal(q["remaining_principal"]) == Decimal("20000.00")

    # Top up enough and repay interest only first
    interest = Decimal(q["unpaid_interest"])
    client.post(
        f"/users/{user['id']}/payment-balance/top-up",
        json={"amount": str(interest + Decimal("5000.00"))},
    )
    partial = client.post(
        f"/contracts/{contract_id}/early-repayment",
        json={
            "amount": str(interest + Decimal("1000.00")),
            "user_id": user["id"],
            "as_of": as_of.isoformat(),
        },
    )
    assert partial.status_code == 201, partial.text
    body = partial.json()
    assert Decimal(body["interest_paid"]) == interest
    assert Decimal(body["principal_paid"]) == Decimal("1000.00")
    assert Decimal(body["remaining_principal"]) == Decimal("19000.00")
    assert body["payment"]["contract_status"] == "ACTIVE"

    schedule_after = client.get(f"/contracts/{contract_id}/schedule").json()
    assert len(schedule_after) == 1
    assert schedule_after[0]["status"] != "PAID"


def test_overdue_fine_penalty_and_negative_payment_balance(client: TestClient) -> None:
    registered = _register_user(
        client,
        email="overdue@example.com",
        income="100000.00",
        obligations="0.00",
    )
    user = registered["user"]
    loan = _products(client)["MICRO_LOAN"]
    app_resp = client.post(
        "/applications",
        json=_app_payload(loan, registered["client_id"], amount="2000.00", term=7),
    )
    application_id = app_resp.json()["id"]
    assert _submit_and_drain(client, application_id)["status"] == "APPROVED"
    _disburse(client, application_id)
    contract_id = client.get(f"/applications/{application_id}/contract").json()["id"]
    schedule = client.get(f"/contracts/{contract_id}/schedule").json()
    first = schedule[0]
    assert first["due_date"] is not None
    assert len(schedule) == 1

    from datetime import date, timedelta

    due = date.fromisoformat(first["due_date"][:10])
    as_of = due + timedelta(days=3)
    processed = client.post(
        f"/contracts/{contract_id}/overdue/process",
        params={"as_of": as_of.isoformat()},
    )
    assert processed.status_code == 200, processed.text
    assert processed.json()["processed"] >= 1

    user_after = client.get(f"/users/{user['id']}").json()
    assert Decimal(user_after["payment_balance"]) < 0

    schedule_after = client.get(f"/contracts/{contract_id}/schedule").json()
    paid_first = next(i for i in schedule_after if i["period_number"] == 1)
    assert paid_first["status"] == "PAID"
    assert Decimal(paid_first["fine_amount"]) > 0


def test_client_logs_ingest(client: TestClient) -> None:
    response = client.post(
        "/client-logs",
        json={
            "level": "WARN",
            "message": "ui_test_event",
            "context": {"path": "/products", "status": 400},
        },
    )
    assert response.status_code == 204

    bad = client.post("/client-logs", json={"level": "DEBUG", "message": "nope"})
    assert bad.status_code == 422
