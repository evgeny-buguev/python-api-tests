from typing import Annotated

from pydantic import Field, TypeAdapter

from api_tests.models import User

# The JSON Schema checks the wire format. User also validates coordinate ranges in Python.
USER_LIST_SCHEMA = TypeAdapter(Annotated[list[User], Field(min_length=1)]).json_schema()
