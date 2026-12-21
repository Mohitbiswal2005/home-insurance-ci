from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from insurance.models.base import Base

if TYPE_CHECKING:
    from insurance.models.home import Home


class Homeowner(Base):
    __tablename__ = "hi_homeowners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)

    homes: Mapped[list[Home]] = relationship(
        "Home",
        back_populates="owner",
        order_by="Home.id",
    )
