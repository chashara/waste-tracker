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
    assert lines[0] == "date;restaurant;ingredient;category;kg;price_per_kg;cost;entries;reasons;notes"
    cells = lines[1].split(";")
    assert cells[1:9] == ["Test Restaurant", "Salmon", "Fish", "2,5", "18,0", "45,0", "1", "spoilage"]
    assert cells[9] == "'=cmd"  # can't run as a formula


def test_csv_export_filters_by_restaurant(client):
    for rid in (1, 2):
        client.post("/api/waste", json={"restaurant_id": rid, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "spoilage"})
    lines = client.get("/api/export/waste.csv", params={"restaurant_id": 2}).content.decode("utf-8-sig").strip().splitlines()
    assert len(lines) == 2
    assert "Second Restaurant" in lines[1]


def waste(**overrides):
    data = {"restaurant_id": 1, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "spoilage"}
    data.update(overrides)
    return data


def csv_rows(client, **params):
    lines = client.get("/api/export/waste.csv", params=params).content.decode("utf-8-sig").strip().splitlines()
    return [line.split(";") for line in lines[1:]]


def test_csv_merges_same_ingredient_on_same_day(client):
    client.post("/api/waste", json=waste(amount=1.5, reason="spoilage", note="morning"))
    client.post("/api/waste", json=waste(amount=500, unit="g", reason="trimming", note="evening"))
    client.post("/api/waste", json=waste(amount=1, reason="spoilage", note="morning"))  # same reason and note again

    rows = csv_rows(client)
    assert len(rows) == 1
    _, restaurant, ingredient, _, kg, price, cost, entries, reasons, notes = rows[0]
    assert (restaurant, ingredient) == ("Test Restaurant", "Salmon")
    assert kg == "3,0"  # 1.5 + 0.5 + 1
    assert price == "18,0"
    assert cost == "54,0"
    assert entries == "3"
    assert reasons == "spoilage, trimming"  # each reason once
    assert notes == "morning | evening"


def test_csv_keeps_different_ingredients_restaurants_and_days_apart(client):
    client.post("/api/waste", json=waste())
    client.post("/api/waste", json=waste(ingredient_id=2, amount=10, unit="pcs"))  # eggs
    client.post("/api/waste", json=waste(restaurant_id=2))
    client.post("/api/waste", json=waste(waste_date="2020-01-01"))
    assert len(csv_rows(client)) == 4


def test_csv_does_not_merge_entries_with_different_prices(client, db_session):
    from app import models

    client.post("/api/waste", json=waste(amount=1))
    db_session.get(models.Ingredient, 1).price_per_kg = 20.0
    db_session.commit()
    client.post("/api/waste", json=waste(amount=1))

    rows = csv_rows(client)
    assert sorted(r[5] for r in rows) == ["18,0", "20,0"]  # price stays correct per row
    assert sum(float(r[6].replace(",", ".")) for r in rows) == 38.0