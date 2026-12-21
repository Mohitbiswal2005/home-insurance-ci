import pytest


def test_register_owner_and_read_empty_homes(flask_client):
    resp = flask_client.post(
        "/owners",
        json={"name": "  Mira Demo  ", "email": "  MIRA@Example.Test  "},
    )
    assert resp.status_code == 201
    owner = resp.get_json()
    assert owner["name"] == "Mira Demo"
    assert owner["email"] == "mira@example.test"

    detail = flask_client.get(f"/owners/{owner['id']}")
    assert detail.status_code == 200
    assert detail.get_json() == {
        "id": owner["id"],
        "name": "Mira Demo",
        "email": "mira@example.test",
        "homes": [],
    }


def test_duplicate_email_case_insensitive_returns_409(flask_client):
    first = flask_client.post(
        "/owners",
        json={"name": "Mira Demo", "email": "mira@example.test"},
    )
    assert first.status_code == 201

    dup = flask_client.post(
        "/owners",
        json={"name": "Another Mira", "email": "MIRA@EXAMPLE.TEST"},
    )
    assert dup.status_code == 409

    owner_id = first.get_json()["id"]
    assert flask_client.get(f"/owners/{owner_id}").status_code == 200
    assert flask_client.get(f"/owners/{owner_id + 1}").status_code == 404


def test_missing_owner_returns_404(flask_client):
    assert flask_client.get("/owners/999").status_code == 404
    resp = flask_client.post(
        "/owners/999/homes",
        json={
            "address": "10 Demo Lane",
            "city": "Pune",
            "rebuild_value": "2000000.00",
        },
    )
    assert resp.status_code == 404


@pytest.mark.parametrize("bad_amount", ["0", "0.00", "-500.00", "1000.123", "100.000"])
def test_invalid_rebuild_value_returns_422(flask_client, bad_amount):
    owner_id = flask_client.post(
        "/owners",
        json={"name": "Mira Demo", "email": "mira@example.test"},
    ).get_json()["id"]

    resp = flask_client.post(
        f"/owners/{owner_id}/homes",
        json={
            "address": "10 Demo Lane",
            "city": "Pune",
            "rebuild_value": bad_amount,
        },
    )
    assert resp.status_code == 422


def test_registration_validation_and_city_filter(flask_client):
    assert (
        flask_client.post(
            "/owners",
            json={"name": "   ", "email": "bad-email"},
        ).status_code
        == 422
    )
    assert (
        flask_client.post(
            "/owners",
            json={"name": "Mira", "email": "mira@example.test", "id": 10},
        ).status_code
        == 422
    )
    assert flask_client.get("/owners/0").status_code == 422

    owner_id = flask_client.post(
        "/owners",
        json={"name": "Mira Demo", "email": "mira@example.test"},
    ).get_json()["id"]

    pune = flask_client.post(
        f"/owners/{owner_id}/homes",
        json={
            "address": "10 Demo Lane",
            "city": "Pune",
            "rebuild_value": "2000000.00",
        },
    )
    kochi = flask_client.post(
        f"/owners/{owner_id}/homes",
        json={
            "address": "20 Example Road",
            "city": "Kochi",
            "rebuild_value": "1200000.00",
        },
    )
    assert pune.status_code == 201
    assert kochi.status_code == 201

    all_homes = flask_client.get("/homes").get_json()
    assert [h["id"] for h in all_homes] == [
        pune.get_json()["id"],
        kochi.get_json()["id"],
    ]

    pune_homes = flask_client.get("/homes?city=Pune").get_json()
    assert len(pune_homes) == 1
    assert pune_homes[0]["city"] == "Pune"
    assert pune_homes[0]["rebuild_value"] == "2000000.00"
    assert flask_client.get("/homes?city=Jaipur").get_json() == []
