import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from api_tests.models import Coordinates, Post, User
from api_tests.schema_checks import user_list_errors
from api_tests.schemas import USER_LIST_SCHEMA

pytestmark = pytest.mark.offline


@pytest.fixture
def user():
    return {
        "id": 1,
        "name": "Anna",
        "email": "anna1@example.com",
        "address": {"city": "Oslo", "geo": {"lat": "59.91", "lng": "10.75"}},
        "company": {"name": "Example"},
    }


def test_schema_accepts_valid_user_and_additional_fields(user):
    Draft202012Validator.check_schema(USER_LIST_SCHEMA)
    user["new_field"] = True
    assert user_list_errors([user]) == []
    assert User.model_validate(user).id == 1


@pytest.mark.parametrize("payload", [[], {}, None])
def test_users_must_be_a_nonempty_array(payload):
    assert user_list_errors(payload)


@pytest.mark.parametrize("field", ["id", "name", "email", "address", "company"])
def test_missing_user_field(user, field):
    del user[field]
    errors = user_list_errors([user])
    assert len(errors) == 1
    assert errors[0].startswith("$[0]:") and field in errors[0]
    with pytest.raises(ValidationError) as exc:
        User.model_validate(user)
    assert exc.value.errors()[0]["loc"] == (field,)


def test_missing_nested_field_reports_its_parent(user):
    del user["address"]["city"]
    errors = user_list_errors([user])
    assert len(errors) == 1
    assert errors[0].startswith("$[0].address:") and "city" in errors[0]


def test_all_error_paths_in_second_user(user):
    invalid = {
        **user,
        "id": "2",
        "name": "  ",
        "address": {"city": "", "geo": user["address"]["geo"]},
    }
    paths = [error.split(": ", 1)[0] for error in user_list_errors([user, invalid])]
    assert sorted(paths) == ["$[1].address.city", "$[1].id", "$[1].name"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", 0),
        ("id", "1"),
        ("id", True),
        ("name", ""),
        ("name", "  "),
        ("email", "user.example.com"),
        ("email", "@"),
        ("email", "a b@example.com"),
        ("email", 3),
    ],
)
def test_invalid_user_fields_rejected_by_both_validators(user, field, value):
    user[field] = value
    errors = user_list_errors([user])
    assert len(errors) == 1 and errors[0].startswith(f"$[0].{field}:")
    with pytest.raises(ValidationError) as exc:
        User.model_validate(user)
    assert exc.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize(
    "lat,lng", [("-90", "-180"), ("90", "180"), ("0", "0"), ("55.75", "120.5")]
)
def test_valid_coordinates(lat, lng):
    coordinates = Coordinates(lat=lat, lng=lng)
    assert (coordinates.lat, coordinates.lng) == (lat, lng)


@pytest.mark.parametrize("field,limit", [("lat", 90), ("lng", 180)])
@pytest.mark.parametrize("invalid", ["below", "above", "abc", "", "55,75", "nan", "inf", 5])
def test_invalid_coordinates(user, field, limit, invalid):
    value = {"below": str(-limit - 1), "above": str(limit + 1)}.get(invalid, invalid)
    user["address"]["geo"][field] = value
    with pytest.raises(ValidationError) as exc:
        User.model_validate(user)
    assert exc.value.errors()[0]["loc"] == ("address", "geo", field)


@pytest.mark.parametrize(
    "field, value", [("title", "   "), ("body", ""), ("userId", "1"), ("id", 0)]
)
def test_invalid_post_fields(field, value):
    post = {"id": 1, "userId": 1, "title": "Title", "body": "Body"}
    post[field] = value
    with pytest.raises(ValidationError) as exc:
        Post.model_validate(post)
    assert exc.value.errors()[0]["loc"] == (field,)
