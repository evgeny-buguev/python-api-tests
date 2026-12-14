from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

NonBlank = Annotated[str, Field(pattern=r"\S")]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True)


class Coordinates(StrictModel):
    lat: NonBlank
    lng: NonBlank

    @field_validator("lat")
    @classmethod
    def valid_latitude(cls, value: str) -> str:
        if not -90 <= float(value) <= 90:
            raise ValueError("Latitude must be within [-90, 90]")
        return value

    @field_validator("lng")
    @classmethod
    def valid_longitude(cls, value: str) -> str:
        if not -180 <= float(value) <= 180:
            raise ValueError("Longitude must be within [-180, 180]")
        return value


class Address(StrictModel):
    city: NonBlank
    geo: Coordinates


class Company(StrictModel):
    name: NonBlank


class User(StrictModel):
    id: int = Field(gt=0)
    name: NonBlank
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    address: Address
    company: Company


class Post(StrictModel):
    id: int = Field(gt=0)
    title: NonBlank
    body: NonBlank
    userId: int = Field(gt=0)
