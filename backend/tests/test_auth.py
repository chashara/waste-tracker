import time

import pytest

from app import auth


@pytest.fixture(autouse=True)
def reset_login_attempts():
    auth._failed.clear()
    yield
    auth._failed.clear()


@pytest.fixture()
def with_password(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "correct horse")


def login(client, password="correct horse"):
    return client.post("/api/auth/login", json={"password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


NEW_INGREDIENT = {"name": "Mascarpone", "category": "Dairy", "price_per_kg": 9.5}


def test_login_with_right_password_returns_working_token(raw_client, with_password):
    res = login(raw_client)
    assert res.status_code == 200
    token = res.json()["token"]
    created = raw_client.post("/api/ingredients", json=NEW_INGREDIENT, headers=bearer(token))
    assert created.status_code == 201


def test_login_with_wrong_password_rejected(raw_client, with_password):
    assert login(raw_client, "nope").status_code == 401


def test_admin_endpoints_need_a_token(raw_client, with_password):
    assert raw_client.post("/api/ingredients", json=NEW_INGREDIENT).status_code == 401
    assert raw_client.patch("/api/ingredients/1", json={"price_per_kg": 1}).status_code == 401
    assert raw_client.delete("/api/ingredients/2").status_code == 401
    assert raw_client.get("/api/export/waste.csv").status_code == 401


def test_garbage_and_tampered_tokens_rejected(raw_client, with_password):
    token = login(raw_client).json()["token"]
    expires, signature = token.split(".")
    tampered = f"{int(expires) + 99999}.{signature}"  # longer lifetime, same signature
    for bad in ["", "abc", "1.2.3", tampered]:
        res = raw_client.post("/api/ingredients", json=NEW_INGREDIENT, headers=bearer(bad))
        assert res.status_code == 401, bad


def test_expired_token_rejected(raw_client, with_password):
    old = auth.make_token(now=time.time() - auth.TOKEN_LIFETIME - 10)
    res = raw_client.post("/api/ingredients", json=NEW_INGREDIENT, headers=bearer(old))
    assert res.status_code == 401


def test_token_stops_working_when_password_changes(raw_client, with_password, monkeypatch):
    token = login(raw_client).json()["token"]
    monkeypatch.setenv("ADMIN_PASSWORD", "a different password")
    assert raw_client.post("/api/ingredients", json=NEW_INGREDIENT, headers=bearer(token)).status_code == 401


def test_nothing_works_when_no_password_is_configured(raw_client, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    assert login(raw_client, "").status_code == 503
    assert raw_client.post("/api/ingredients", json=NEW_INGREDIENT).status_code == 503


def test_too_many_wrong_guesses_are_blocked(raw_client, with_password):
    for _ in range(auth.MAX_FAILED_LOGINS):
        assert login(raw_client, "wrong").status_code == 401
    assert login(raw_client, "wrong").status_code == 429
    assert login(raw_client).status_code == 429  # even the right one waits


def test_staff_endpoints_stay_open(raw_client, with_password):
    assert raw_client.get("/api/ingredients").status_code == 200
    assert raw_client.get("/api/restaurants").status_code == 200
    body = {"restaurant_id": 1, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "spoilage"}
    assert raw_client.post("/api/waste", json=body).status_code == 201