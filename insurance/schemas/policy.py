from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from insurance.schemas.registration import MoneyOut, parse_positive_money

PolicyStatus = Literal["ACTIVE", "CANCELLED"]


class PolicyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_number: str
    sum_insured: Decimal

    @field_validator("policy_number", mode="before")
    @classmethod
    def validate_policy_number(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("policy_number must be a string.")
        cleaned = value.strip().upper()
        if not cleaned or len(cleaned) > 30:
            raise ValueError("policy_number must be between 1 and 30 characters.")
        return cleaned

    @field_validator("sum_insured", mode="before")
    @classmethod
    def validate_sum_insured(cls, value: object) -> Decimal:
        return parse_positive_money(value)


class PolicyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    home_id: int
    policy_number: str
    sum_insured: MoneyOut
    annual_premium: MoneyOut
    status: PolicyStatus


class PolicyDetailRead(PolicyRead):
    city: str
    owner_name: str
