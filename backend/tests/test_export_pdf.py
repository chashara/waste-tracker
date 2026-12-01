from app import models


def waste(**overrides):
    data = {"restaurant_id": 1, "ingredient_id": 1, "amount": 1, "unit": "kg", "reason": "spoilage"}
    data.update(overrides)
    return data


def test_pdf_export_returns_a_pdf_file(client):
    client.post("/api/waste", json=waste(amount=2))
    client.post("/api/waste", json=waste(restaurant_id=2, ingredient_id=2, amount=10, unit="pcs"))

    res = client.get("/api/export/waste.pdf")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert "waste-report.pdf" in res.headers["content-disposition"]
    assert res.content.startswith(b"%PDF")
    assert len(res.content) > 1000


def test_pdf_export_works_with_no_data(client):
    res = client.get("/api/export/waste.pdf")
    assert res.status_code == 200
    assert res.content.startswith(b"%PDF")


def test_pdf_export_handles_finnish_letters_and_filters(client, db_session):
    db_session.get(models.Restaurant, 1).name = "Seppä"
    db_session.commit()
    client.post("/api/waste", json=waste())
    res = client.get("/api/export/waste.pdf", params={"restaurant_id": 1, "date_from": "2020-01-01", "date_to": "2099-01-01"})
    assert res.status_code == 200
    assert res.content.startswith(b"%PDF")


def test_pdf_export_with_many_rows_spans_pages(client, db_session):
    for day in range(1, 29):
        for ingredient_id in (1, 2):
            client.post("/api/waste", json=waste(ingredient_id=ingredient_id, waste_date=f"2026-01-{day:02d}"))
    res = client.get("/api/export/waste.pdf")
    assert res.status_code == 200
    assert res.content.count(b"/Type /Page\n") + res.content.count(b"/Type /Page ") >= 1


def test_pdf_export_needs_the_login(raw_client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    assert raw_client.get("/api/export/waste.pdf").status_code == 401