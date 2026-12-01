from app import models


def add_entries(client, count=3):
    for _ in range(count):
        res = client.post(
            "/api/waste",
            json={"restaurant_id": 1, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "spoilage"},
        )
        assert res.status_code == 201


def test_delete_all_waste(client, db_session):
    add_entries(client, 3)
    res = client.delete("/api/admin/waste", params={"confirm": "DELETE"})
    assert res.status_code == 200
    assert res.json() == {"deleted": 3}
    assert client.get("/api/waste").json() == []


def test_restaurants_and_ingredients_are_kept(client, db_session):
    add_entries(client, 2)
    client.delete("/api/admin/waste", params={"confirm": "DELETE"})
    assert db_session.query(models.Restaurant).count() == 2
    assert db_session.query(models.Ingredient).count() == 2


def test_nothing_is_deleted_without_confirmation(client):
    add_entries(client, 2)
    assert client.delete("/api/admin/waste").status_code == 400
    assert client.delete("/api/admin/waste", params={"confirm": "yes"}).status_code == 400
    assert client.delete("/api/admin/waste", params={"confirm": "delete"}).status_code == 400
    assert len(client.get("/api/waste").json()) == 2


def test_deleting_when_empty_is_fine(client):
    assert client.delete("/api/admin/waste", params={"confirm": "DELETE"}).json() == {"deleted": 0}


def test_needs_the_login(raw_client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    assert raw_client.delete("/api/admin/waste", params={"confirm": "DELETE"}).status_code == 401