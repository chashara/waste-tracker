from app import models


def new(**overrides):
    data = {"name": "Mascarpone", "category": "Dairy", "price_per_kg": 9.5}
    data.update(overrides)
    return data


def test_create_ingredient(client):
    res = client.post("/api/ingredients", json=new())
    assert res.status_code == 201
    body = res.json()
    assert body["name"] == "Mascarpone"
    assert body["price_per_kg"] == 9.5
    assert body["grams_per_piece"] is None
    assert any(i["name"] == "Mascarpone" for i in client.get("/api/ingredients").json())


def test_create_cleans_whitespace_and_defaults_category(client):
    body = client.post("/api/ingredients", json={"name": "  Tonka   bean ", "price_per_kg": 80}).json()
    assert body["name"] == "Tonka bean"
    assert body["category"] == "Other"


def test_duplicate_name_rejected_ignoring_case(client):
    assert client.post("/api/ingredients", json=new(name="salmon")).status_code == 409


def test_invalid_values_rejected(client):
    assert client.post("/api/ingredients", json=new(price_per_kg=0)).status_code == 422
    assert client.post("/api/ingredients", json=new(price_per_kg=-3)).status_code == 422
    assert client.post("/api/ingredients", json=new(name="   ")).status_code == 422
    assert client.post("/api/ingredients", json=new(grams_per_piece=0)).status_code == 422


def test_update_price_keeps_old_entries_cost(client):
    client.post("/api/waste", json={"restaurant_id": 1, "ingredient_id": 1, "amount": 2, "unit": "kg", "reason": "spoilage"})

    res = client.patch("/api/ingredients/1", json={"price_per_kg": 25})
    assert res.status_code == 200
    assert res.json()["price_per_kg"] == 25

    old = client.get("/api/waste").json()[0]
    assert old["cost"] == 36.0  # 2 kg at the old price of 18
    new_entry = client.post(
        "/api/waste", json={"restaurant_id": 1, "ingredient_id": 1, "amount": 2, "unit": "kg", "reason": "spoilage"}
    ).json()
    assert new_entry["cost"] == 50.0


def test_update_only_changes_given_fields(client):
    body = client.patch("/api/ingredients/2", json={"category": "Eggs"}).json()
    assert body["category"] == "Eggs"
    assert body["price_per_kg"] == 4.0
    assert body["grams_per_piece"] == 60


def test_update_can_clear_grams_per_piece(client):
    body = client.patch("/api/ingredients/2", json={"grams_per_piece": None}).json()
    assert body["grams_per_piece"] is None


def test_update_rejects_null_price_and_duplicate_name(client):
    assert client.patch("/api/ingredients/1", json={"price_per_kg": None}).status_code == 422
    assert client.patch("/api/ingredients/1", json={"name": "eggs"}).status_code == 409
    assert client.patch("/api/ingredients/1", json={"name": "Salmon"}).status_code == 200  # its own name is fine


def test_update_unknown_returns_404(client):
    assert client.patch("/api/ingredients/99", json={"price_per_kg": 1}).status_code == 404


def test_delete_unused_ingredient(client):
    assert client.delete("/api/ingredients/2").status_code == 204
    assert client.delete("/api/ingredients/2").status_code == 404


def test_delete_blocked_when_used(client):
    client.post("/api/waste", json={"restaurant_id": 1, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "spoilage"})
    res = client.delete("/api/ingredients/1")
    assert res.status_code == 409
    assert "1 waste entries" in res.json()["detail"]


def test_csv_export(client, db_session):
    client.post(
        "/api/waste",
        json={"restaurant_id": 1, "ingredient_id": 1, "amount": 2.5, "unit": "kg", "reason": "spoilage", "note": "=cmd"},
    )
    res = client.get("/api/export/waste.csv")
    assert res.status_code == 200
    assert "attachment" in res.headers["content-disposition"]
    lines = res.content.decode("utf-8-sig").strip().splitlines()
    assert lines[0] == "date;restaurant;ingredient;category;kg;price_per_kg;cost;reason;note"
    cells = lines[1].split(";")
    assert cells[1:8] == ["Test Restaurant", "Salmon", "Fish", "2,5", "18,0", "45,0", "spoilage"]
    assert cells[8] == "'=cmd"  # can't run as a formula


def test_csv_export_filters_by_restaurant(client):
    for rid in (1, 2):
        client.post("/api/waste", json={"restaurant_id": rid, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "spoilage"})
    lines = client.get("/api/export/waste.csv", params={"restaurant_id": 2}).content.decode("utf-8-sig").strip().splitlines()
    assert len(lines) == 2
    assert "Second Restaurant" in lines[1]