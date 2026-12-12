from unittest.mock import Mock

import pytest
import requests

from api_client import ApiClient, get_user

pytestmark = pytest.mark.offline
BASE_URL = "https://example.test/api"


@pytest.fixture
def session(monkeypatch):
    transport = Mock(spec=requests.Session)
    monkeypatch.setattr(requests, "Session", lambda: transport)
    return transport


def test_get_user_uses_default_timeout_and_closes_session(session):
    session.request.return_value.json.return_value = {"id": 1, "name": "Ivan"}
    assert get_user(BASE_URL, 1) == {"id": 1, "name": "Ivan"}
    session.request.assert_called_once_with("GET", f"{BASE_URL}/users/1", timeout=10)
    session.request.return_value.raise_for_status.assert_called_once_with()
    session.close.assert_called_once_with()


def test_explicit_timeout_overrides_default_for_one_request(session):
    with ApiClient(f"{BASE_URL}/", timeout=7) as client:
        client.get("/users", timeout=(2, 5))
        session.request.assert_called_once_with("GET", f"{BASE_URL}/users", timeout=(2, 5))
        client.get("users/2")
        session.request.assert_called_with("GET", f"{BASE_URL}/users/2", timeout=7)
        session.close.assert_not_called()
    session.close.assert_called_once_with()


@pytest.mark.parametrize("status", [401, 404, 500])
def test_get_user_propagates_http_error_and_closes_session(session, status):
    response = requests.Response()
    response.status_code = status
    session.request.return_value = response
    with pytest.raises(requests.HTTPError) as exc:
        get_user(BASE_URL, 1)
    assert exc.value.response is response
    session.close.assert_called_once_with()


def test_transport_timeout_still_closes_session(session):
    session.request.side_effect = requests.Timeout("No response")
    with pytest.raises(requests.Timeout):
        get_user(BASE_URL, 1)
    session.close.assert_called_once_with()


def test_invalid_json_still_closes_session(session):
    session.request.return_value.json.side_effect = requests.JSONDecodeError("Invalid JSON", "?", 0)
    with pytest.raises(requests.JSONDecodeError):
        get_user(BASE_URL, 1)
    session.close.assert_called_once_with()
