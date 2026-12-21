from decimal import Decimal, InvalidOperation
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer, field_validator

MAX_MONEY = Decimal("9999999999.99")
TWO_PLACES = Decimal("0.01")

MoneyOut = Annotated[
    Decimal,
    PlainSerializer(lambda v: f"{Decimal(v):.2f}", return_type=str),
]


def parse_positive_money(value: object) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("Amount must be a decimal number.")
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise ValueError("Amount is required.")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Amount must be a valid decimal.") from exc

    if not amount.is_finite():
        raise ValueError("Amount must be a finite number.")
    exponent = amount.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise ValueError("Amount cannot have more than two decimal places.")
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    if amount > MAX_MONEY:
        raise ValueError("Amount exceeds maximum of 10 integer digits.")
    return amount.quantize(TWO_PLACES)


def parse_clean_text(value: object, max_length: int, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string.")
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be blank.")
    if len(cleaned) > max_length:
        raise ValueError(f"{field_name} must be at most {max_length} characters.")
    return cleaned


class OwnerCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    email: str

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> str:
        return parse_clean_text(value, 80, "name")

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("email must be a string.")
        cleaned = value.strip().lower()
        if not cleaned or len(cleaned) > 120:
            raise ValueError("email must be between 1 and 120 characters.")
        if any(ch.isspace() for ch in cleaned):
            raise ValueError("email cannot contain whitespace.")
        parts = cleaned.split("@")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError("email must have a non-empty local part and domain.")
        return cleaned


class OwnerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class HomeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    address: str
    city: str
    rebuild_value: Decimal

    @field_validator("address", mode="before")
    @classmethod
    def validate_address(cls, value: object) -> str:
        return parse_clean_text(value, 160, "address")

    @field_validator("city", mode="before")
    @classmethod
    def validate_city(cls, value: object) -> str:
        return parse_clean_text(value, 60, "city")

    @field_validator("rebuild_value", mode="before")
    @classmethod
    def validate_rebuild_value(cls, value: object) -> Decimal:
        return parse_positive_money(value)


class HomeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    address: str
    city: str
    rebuild_value: MoneyOut


class HomeSummaryRead(BaseModel):
    id: int
    address: str
    city: str
    rebuild_value: MoneyOut
    active_policy_number: str | None = None


class OwnerDetailRead(BaseModel):
    id: int
    name: str
    email: str
    homes: list[HomeSummaryRead]
