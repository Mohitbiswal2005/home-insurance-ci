from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from insurance.models.base import Base

if TYPE_CHECKING:
    from insurance.models.home import Home


class Policy(Base):
    __tablename__ = "hi_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    home_id: Mapped[int] = mapped_column(
        ForeignKey("hi_homes.id"),
        nullable=False,
    )
    policy_number: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    sum_insured: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    annual_premium: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False)

    home: Mapped[Home] = relationship("Home", back_populates="policies")
