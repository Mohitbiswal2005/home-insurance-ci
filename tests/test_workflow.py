from insurance.repositories.policy_repository import PolicyRepository


def test_cross_api_home_insurance_workflow(
    flask_client,
    fastapi_client,
    session_factory,
):
    owner_resp = flask_client.post(
        "/owners",
        json={"name": "Mira Demo", "email": "mira@example.test"},
    )
    assert owner_resp.status_code == 201
    owner_id = owner_resp.get_json()["id"]

    pune_id = flask_client.post(
        f"/owners/{owner_id}/homes",
        json={
            "address": "10 Demo Lane",
            "city": "Pune",
            "rebuild_value": "2000000.00",
        },
    ).get_json()["id"]
    kochi_id = flask_client.post(
        f"/owners/{owner_id}/homes",
        json={
            "address": "20 Example Road",
            "city": "Kochi",
            "rebuild_value": "1200000.00",
        },
    ).get_json()["id"]

    issued = fastapi_client.post(
        f"/homes/{pune_id}/policies",
        json={"policy_number": "HOME-101", "sum_insured": "1500000.00"},
    )
    assert issued.status_code == 201
    policy_id = issued.json()["id"]
    assert issued.json()["annual_premium"] == "4500.00"
    assert issued.json()["status"] == "ACTIVE"

    duplicate = fastapi_client.post(
        f"/homes/{pune_id}/policies",
        json={"policy_number": "HOME-102", "sum_insured": "1000000.00"},
    )
    assert duplicate.status_code == 409

    summary_before = flask_client.get(f"/owners/{owner_id}").get_json()
    assert {h["id"]: h["active_policy_number"] for h in summary_before["homes"]} == {
        pune_id: "HOME-101",
        kochi_id: None,
    }

    detail = fastapi_client.get(f"/policies/{policy_id}").json()
    assert detail["city"] == "Pune"
    assert detail["owner_name"] == "Mira Demo"

    cancel_resp = fastapi_client.patch(f"/policies/{policy_id}/cancel")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "CANCELLED"

    summary_after_cancel = flask_client.get(f"/owners/{owner_id}").get_json()
    assert {
        h["id"]: h["active_policy_number"] for h in summary_after_cancel["homes"]
    } == {
        pune_id: None,
        kochi_id: None,
    }

    replacement = fastapi_client.post(
        f"/homes/{pune_id}/policies",
        json={"policy_number": "HOME-102", "sum_insured": "1000000.00"},
    )
    assert replacement.status_code == 201

    summary_after_replace = flask_client.get(f"/owners/{owner_id}").get_json()
    assert {
        h["id"]: h["active_policy_number"] for h in summary_after_replace["homes"]
    } == {
        pune_id: "HOME-102",
        kochi_id: None,
    }

    with session_factory() as session:
        active_rows = PolicyRepository(session).list_active_policy_summaries()
    assert len(active_rows) == 1
    assert active_rows[0][:3] == ("Mira Demo", "Pune", "HOME-102")
