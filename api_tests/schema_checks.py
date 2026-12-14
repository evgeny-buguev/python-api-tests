from jsonschema import Draft202012Validator

from api_tests.schemas import USER_LIST_SCHEMA

user_list_validator = Draft202012Validator(USER_LIST_SCHEMA)


def user_list_errors(payload: object) -> list[str]:
    """Report every invalid field, including its array index and nested path."""
    return [
        f"{error.json_path}: {error.message}" for error in user_list_validator.iter_errors(payload)
    ]
