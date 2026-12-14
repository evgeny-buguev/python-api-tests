from collections import Counter

import pytest

from api_client import ApiClient, get_user
from api_tests.models import User
from api_tests.schema_checks import user_list_errors
from settings import DUMMYJSON_USERNAME


@pytest.fixture(scope="module")
def users_snapshot(base_url):
    # One read-only response for all comparisons with individual GETs.
    with ApiClient(base_url) as client:
        return client.get("/users")


def test_user_list_contract_and_unique_ids(users_snapshot):
    assert users_snapshot.status_code == 200, users_snapshot.text
    data = users_snapshot.json()
    errors = user_list_errors(data)
    assert not errors, "\n".join(errors)
    counts = Counter(user["id"] for user in data)
    duplicates = [user_id for user_id, count in counts.items() if count > 1]
    assert not duplicates, f"Duplicate user IDs: {duplicates}"


@pytest.mark.parametrize("user_id", range(1, 11))
def test_user_matches_list(api_client, users_snapshot, user_id):
    assert users_snapshot.status_code == 200
    matches = [item for item in users_snapshot.json() if item["id"] == user_id]
    assert len(matches) == 1, f"Expected one record for ID {user_id}"

    response = api_client.get(f"/users/{user_id}")
    assert response.status_code == 200, response.text
    assert response.headers["Content-Type"].split(";")[0].strip() == "application/json"
    detail = User.model_validate(response.json())
    assert detail.id == user_id
    assert detail == User.model_validate(matches[0])


@pytest.mark.parametrize("user_id", [0, 11, 999])
def test_missing_user(api_client, user_id):
    response = api_client.get(f"/users/{user_id}")
    assert response.status_code == 404, response.text


def test_get_user_real_api(base_url):
    user = User.model_validate(get_user(base_url, 1))
    assert user.id == 1


def test_auth_with_token(dummyjson_client, auth_token):
    response = dummyjson_client.get("/auth/me", headers={"Authorization": f"Bearer {auth_token}"})

    assert response.status_code == 200
    assert response.json()["username"] == DUMMYJSON_USERNAME


def test_auth_without_token(dummyjson_client):
    response = dummyjson_client.get("/auth/me")

    assert response.status_code == 401, response.text


def test_auth_invalid_token(dummyjson_client):
    response = dummyjson_client.get("/auth/me", headers={"Authorization": "Bearer wrong-token"})

    assert response.status_code == 401, response.text


def test_auth_wrong_password(dummyjson_client):
    response = dummyjson_client.post(
        "/auth/login", json={"username": DUMMYJSON_USERNAME, "password": "wrong-password"}
    )

    assert response.status_code == 400
    assert "accessToken" not in response.json(), "Сервер выдал токен при неверном пароле"
