from decimal import Decimal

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


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_products_seeded(client: TestClient) -> None:
    products = _products(client)
    assert "CONSUMER_CREDIT" in products
    assert "MICRO_LOAN" in products
    assert products["CONSUMER_CREDIT"]["min_annual_rate"] == "20.0000"
    assert products["MICRO_LOAN"]["max_term"] == 60


def test_credit_approve_creates_contract_and_schedule(client: TestClient) -> None:
    person = _create_client(client)
    credit = _products(client)["CONSUMER_CREDIT"]

    app_resp = client.post(
        "/applications",
        json={
            "client_id": person["id"],
            "product_id": credit["id"],
            "amount": "100000.00",
            "term": 12,
        },
    )
    assert app_resp.status_code == 201, app_resp.text
    application_id = app_resp.json()["id"]

    submit = client.post(f"/applications/{application_id}/submit")
    assert submit.status_code == 200, submit.text
    body = submit.json()
    assert body["status"] == "APPROVED"
    assert body["annual_rate"] is not None
    rate = Decimal(body["annual_rate"])
    assert Decimal("20") <= rate <= Decimal("28")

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
        json={
            "client_id": person["id"],
            "product_id": loan["id"],
            "amount": "5000.00",
            "term": 14,
        },
    )
    assert app_resp.status_code == 201
    submit = client.post(f"/applications/{app_resp.json()['id']}/submit")
    assert submit.status_code == 200
    body = submit.json()
    assert body["status"] == "REJECTED"
    assert "loan_income_below_20000" in body["decision_reasons"]


def test_reject_age(client: TestClient) -> None:
    person = _create_client(client, age=18)
    credit = _products(client)["CONSUMER_CREDIT"]
    app_resp = client.post(
        "/applications",
        json={
            "client_id": person["id"],
            "product_id": credit["id"],
            "amount": "50000.00",
            "term": 12,
        },
    )
    submit = client.post(f"/applications/{app_resp.json()['id']}/submit")
    body = submit.json()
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
        json={
            "client_id": person["id"],
            "product_id": loan["id"],
            "amount": "2000.00",
            "term": 7,
        },
    )
    submit = client.post(f"/applications/{app_resp.json()['id']}/submit")
    assert submit.json()["status"] == "APPROVED", submit.text

    contract_id = client.get(f"/applications/{app_resp.json()['id']}/contract").json()["id"]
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
