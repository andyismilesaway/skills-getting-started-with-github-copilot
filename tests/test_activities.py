import pytest
from fastapi.testclient import TestClient

import src.app as app_module


@pytest.fixture
def activity_data(monkeypatch):
    activities = {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 12,
            "participants": ["existing@example.com"],
        },
        "Art Club": {
            "description": "Make art",
            "schedule": "Mondays",
            "max_participants": 10,
            "participants": [],
        },
    }
    monkeypatch.setattr(app_module, "activities", activities)
    return activities


@pytest.fixture
def client(activity_data):
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_root_redirects_to_static_page(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_list_activities(client, activity_data):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == activity_data


def test_signup_updates_activities(client):
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "new@example.com"}
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Signed up new@example.com for Chess Club"}
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com",
        "new@example.com",
    ]


@pytest.mark.parametrize(
    ("activity", "params", "status", "detail"),
    [
        (
            "Chess Club",
            {"email": "existing@example.com"},
            400,
            "Student already signed up for this activity",
        ),
        ("Unknown", {"email": "new@example.com"}, 404, "Activity not found"),
        ("Chess Club", {}, 422, None),
    ],
)
def test_signup_errors_leave_activities_unchanged(client, activity, params, status, detail):
    before = client.get("/activities").json()

    response = client.post(f"/activities/{activity}/signup", params=params)

    assert response.status_code == status
    if detail is not None:
        assert response.json()["detail"] == detail
    else:
        assert response.json()["detail"][0]["loc"] == ["query", "email"]
    assert client.get("/activities").json() == before


def test_unregister_updates_activities(client):
    response = client.delete(
        "/activities/Chess%20Club/signup", params={"email": "existing@example.com"}
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Unregistered existing@example.com from Chess Club"}
    assert client.get("/activities").json()["Chess Club"]["participants"] == []


@pytest.mark.parametrize(
    ("activity", "params", "status", "detail"),
    [
        ("Unknown", {"email": "existing@example.com"}, 404, "Activity not found"),
        (
            "Chess Club",
            {"email": "missing@example.com"},
            404,
            "Student is not signed up for this activity",
        ),
        ("Chess Club", {}, 422, None),
    ],
)
def test_unregister_errors_leave_activities_unchanged(client, activity, params, status, detail):
    before = client.get("/activities").json()

    response = client.delete(f"/activities/{activity}/signup", params=params)

    assert response.status_code == status
    if detail is not None:
        assert response.json()["detail"] == detail
    else:
        assert response.json()["detail"][0]["loc"] == ["query", "email"]
    assert client.get("/activities").json() == before
