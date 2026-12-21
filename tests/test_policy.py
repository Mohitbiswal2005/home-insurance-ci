from decimal import Decimal

import pytest

from insurance.services.policy_service import calculate_annual_premium


@pytest.mark.parametrize(
    ("sum_insured", "expected"),
    [
        (Decimal("200000.00"), Decimal("1000.00")),
        (Decimal("1500000.00"), Decimal("4500.00")),
        (Decimal("1000005.00"), Decimal("3000.02")),
    ],
)
def test_calculate_annual_premium(sum_insured, expected):
    assert calculate_annual_premium(sum_insured) == expected


def _create_owner_and_home(
    flask_client,
    name: str = "Mira Demo",
    email: str = "mira@example.test",
    city: str = "Pune",
    rebuild_value: str = "2000000.00",
) -> tuple[int, int]:
    owner_id = flask_client.post(
        "/owners",
        json={"name": name, "email": email},
    ).get_json()["id"]
    home_id = flask_client.post(
        f"/owners/{owner_id}/homes",
        json={
            "address": f"10 {city} Street",
            "city": city,
            "rebuild_value": rebuild_value,
        },
    ).get_json()["id"]
    return owner_id, home_id


def test_missing_home_and_missing_policy_return_404(fastapi_client):
    issue = fastapi_client.post(
        "/homes/999/policies",
        json={"policy_number": "HOME-999", "sum_insured": "500000.00"},
    )
    assert issue.status_code == 404
    assert fastapi_client.get("/policies/999").status_code == 404
    assert fastapi_client.patch("/policies/999/cancel").status_code == 404


@pytest.mark.parametrize("bad_amount", ["0", "-100.00", "500000.123"])
def test_invalid_sum_insured_returns_422(flask_client, fastapi_client, bad_amount):
    _, home_id = _create_owner_and_home(flask_client)
    resp = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": "HOME-101", "sum_insured": bad_amount},
    )
    assert resp.status_code == 422


def test_unexpected_fields_rejected_with_422(flask_client, fastapi_client):
    _, home_id = _create_owner_and_home(flask_client)
    resp = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={
            "policy_number": "HOME-101",
            "sum_insured": "1000000.00",
            "annual_premium": "100.00",
        },
    )
    assert resp.status_code == 422


def test_coverage_boundary_above_fails_and_equal_succeeds(flask_client, fastapi_client):
    _, home_id = _create_owner_and_home(flask_client, rebuild_value="1500000.00")

    over = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": "HOME-OVER", "sum_insured": "1500000.01"},
    )
    assert over.status_code == 422

    exact = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": " home-eq ", "sum_insured": "1500000.00"},
    )
    assert exact.status_code == 201
    body = exact.json()
    assert body["policy_number"] == "HOME-EQ"
    assert body["annual_premium"] == "4500.00"
    assert body["status"] == "ACTIVE"


def test_duplicate_cover_returns_409_and_preserves_first_policy(
    flask_client,
    fastapi_client,
):
    _, home_id = _create_owner_and_home(flask_client)

    first = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": "HOME-101", "sum_insured": "1500000.00"},
    )
    assert first.status_code == 201
    first_id = first.json()["id"]

    second = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": "HOME-102", "sum_insured": "1000000.00"},
    )
    assert second.status_code == 409

    fetched = fastapi_client.get(f"/policies/{first_id}")
    assert fetched.status_code == 200
    assert fetched.json()["annual_premium"] == "4500.00"
    assert fetched.json()["status"] == "ACTIVE"


def test_cancelled_policy_can_be_replaced_and_history_retained(
    flask_client,
    fastapi_client,
):
    _, home_id = _create_owner_and_home(flask_client)

    first = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": "HOME-101", "sum_insured": "1500000.00"},
    )
    first_id = first.json()["id"]

    cancelled = fastapi_client.patch(f"/policies/{first_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    assert fastapi_client.patch(f"/policies/{first_id}/cancel").status_code == 409

    same_number = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": "HOME-101", "sum_insured": "1000000.00"},
    )
    assert same_number.status_code == 409

    replacement = fastapi_client.post(
        f"/homes/{home_id}/policies",
        json={"policy_number": "HOME-102", "sum_insured": "1000000.00"},
    )
    assert replacement.status_code == 201
    assert replacement.json()["status"] == "ACTIVE"
    assert replacement.json()["annual_premium"] == "3000.00"

    original = fastapi_client.get(f"/policies/{first_id}")
    assert original.status_code == 200
    assert original.json()["status"] == "CANCELLED"
    assert original.json()["policy_number"] == "HOME-101"


def test_policy_filters_exclude_unrelated_records(flask_client, fastapi_client):
    owner_one, home_one = _create_owner_and_home(
        flask_client,
        name="Mira Demo",
        email="mira@example.test",
        city="Pune",
    )
    owner_two, home_two = _create_owner_and_home(
        flask_client,
        name="Rohan Demo",
        email="rohan@example.test",
        city="Jaipur",
    )

    p1 = fastapi_client.post(
        f"/homes/{home_one}/policies",
        json={"policy_number": "MIRA-1", "sum_insured": "1000000.00"},
    ).json()
    fastapi_client.patch(f"/policies/{p1['id']}/cancel")

    p2 = fastapi_client.post(
        f"/homes/{home_one}/policies",
        json={"policy_number": "MIRA-2", "sum_insured": "1200000.00"},
    ).json()
    p3 = fastapi_client.post(
        f"/homes/{home_two}/policies",
        json={"policy_number": "ROHAN-1", "sum_insured": "800000.00"},
    ).json()

    active_owner_one = fastapi_client.get(
        f"/policies?owner_id={owner_one}&status=ACTIVE"
    )
    assert active_owner_one.status_code == 200
    assert [p["policy_number"] for p in active_owner_one.json()] == [
        p2["policy_number"]
    ]

    cancelled_owner_one = fastapi_client.get(
        f"/policies?owner_id={owner_one}&status=CANCELLED"
    )
    assert [p["policy_number"] for p in cancelled_owner_one.json()] == [
        p1["policy_number"]
    ]

    owner_two_policies = fastapi_client.get(f"/policies?owner_id={owner_two}").json()
    assert [p["policy_number"] for p in owner_two_policies] == [p3["policy_number"]]

    all_active = fastapi_client.get("/policies?status=ACTIVE").json()
    assert [p["policy_number"] for p in all_active] == [
        p2["policy_number"],
        p3["policy_number"],
    ]

    assert fastapi_client.get("/policies?status=UNKNOWN").status_code == 422
    assert (
        fastapi_client.get(f"/policies?owner_id={owner_two}&status=CANCELLED").json()
        == []
    )
