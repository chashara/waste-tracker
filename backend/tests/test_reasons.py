def waste(**overrides):
    data = {"restaurant_id": 1, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "expired"}
    data.update(overrides)
    return data


def test_default_reasons(client):
    assert client.get("/api/reasons").json() == ["expired", "old", "other"]


def test_staff_can_add_a_reason_and_it_shows_up_before_other(client):
    res = client.post("/api/reasons", json={"name": "  Burnt   in oven "})
    assert res.status_code == 200
    assert res.json() == {"name": "Burnt in oven"}
    assert client.get("/api/reasons").json() == ["expired", "old", "Burnt in oven", "other"]


def test_adding_a_known_reason_does_not_duplicate_it(client):
    client.post("/api/reasons", json={"name": "Dropped"})
    assert client.post("/api/reasons", json={"name": "dropped"}).json() == {"name": "Dropped"}
    assert client.post("/api/reasons", json={"name": "EXPIRED"}).json() == {"name": "expired"}
    assert client.get("/api/reasons").json().count("Dropped") == 1


def test_bad_reason_names_rejected(client):
    assert client.post("/api/reasons", json={"name": "   "}).status_code == 422
    assert client.post("/api/reasons", json={"name": "x" * 31}).status_code == 422


def test_waste_can_use_a_custom_reason(client):
    client.post("/api/reasons", json={"name": "Dropped"})
    res = client.post("/api/waste", json=waste(reason="dropped"))
    assert res.status_code == 201
    assert res.json()["reason"] == "Dropped"


def test_waste_with_unknown_reason_rejected(client):
    assert client.post("/api/waste", json=waste(reason="made up")).status_code == 422


def test_old_reasons_still_accepted_for_old_data(client):
    assert client.post("/api/waste", json=waste(reason="spoilage")).status_code == 201


def test_staff_can_add_reasons_without_login(raw_client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    assert raw_client.post("/api/reasons", json={"name": "Dropped"}).status_code == 200
    assert raw_client.post("/api/waste", json=waste(reason="Dropped")).status_code == 201


def test_reason_cannot_run_as_a_formula_in_the_csv(client):
    client.post("/api/reasons", json={"name": "=HYPERLINK"})
    client.post("/api/waste", json=waste(reason="=HYPERLINK"))
    line = client.get("/api/export/waste.csv").content.decode("utf-8-sig").strip().splitlines()[1]
    assert ";'=HYPERLINK;" in line


def test_pdf_survives_reason_with_markup(client):
    client.post("/api/reasons", json={"name": "<b>oops"})
    client.post("/api/waste", json=waste(reason="<b>oops"))
    res = client.get("/api/export/waste.pdf")
    assert res.status_code == 200 and res.content.startswith(b"%PDF")



def test_manager_can_delete_a_custom_reason(client):
    client.post("/api/reasons", json={"name": "Dropped"})
    assert client.delete("/api/reasons", params={"name": "dropped"}).status_code == 204
    assert client.get("/api/reasons").json() == ["expired", "old", "other"]


def test_old_entries_keep_a_deleted_reason(client):
    client.post("/api/reasons", json={"name": "Dropped"})
    client.post("/api/waste", json=waste(reason="Dropped"))
    client.delete("/api/reasons", params={"name": "Dropped"})
    assert client.get("/api/waste").json()[0]["reason"] == "Dropped"
    assert client.post("/api/waste", json=waste(reason="Dropped")).status_code == 422


def test_built_in_and_unknown_reasons_cannot_be_deleted(client):
    assert client.delete("/api/reasons", params={"name": "expired"}).status_code == 404
    assert client.delete("/api/reasons", params={"name": "nope"}).status_code == 404
    assert client.get("/api/reasons").json() == ["expired", "old", "other"]


def test_deleting_a_reason_needs_the_login(raw_client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    raw_client.post("/api/reasons", json={"name": "Dropped"})
    assert raw_client.delete("/api/reasons", params={"name": "Dropped"}).status_code == 401
    assert "Dropped" in raw_client.get("/api/reasons").json()


def test_reason_with_slash_can_be_deleted(client):
    client.post("/api/reasons", json={"name": "a/b"})
    assert client.delete("/api/reasons", params={"name": "a/b"}).status_code == 204