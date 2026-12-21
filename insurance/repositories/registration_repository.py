from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from insurance.models import Home, Homeowner


class RegistrationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_owner_by_id(self, owner_id: int) -> Homeowner | None:
        return self.session.get(Homeowner, owner_id)

    def get_owner_by_email(self, email: str) -> Homeowner | None:
        stmt = select(Homeowner).where(Homeowner.email == email)
        return self.session.scalar(stmt)

    def create_owner(self, name: str, email: str) -> Homeowner:
        owner = Homeowner(name=name, email=email)
        self.session.add(owner)
        self.session.flush()
        return owner

    def get_home_by_id(self, home_id: int) -> Home | None:
        return self.session.get(Home, home_id)

    def create_home(
        self,
        owner_id: int,
        address: str,
        city: str,
        rebuild_value: Decimal,
    ) -> Home:
        home = Home(
            owner_id=owner_id,
            address=address,
            city=city,
            rebuild_value=rebuild_value,
        )
        self.session.add(home)
        self.session.flush()
        return home

    def list_homes_by_owner(self, owner_id: int) -> list[Home]:
        stmt = select(Home).where(Home.owner_id == owner_id).order_by(Home.id)
        return list(self.session.scalars(stmt).all())

    def list_homes(self, city: str | None = None) -> list[Home]:
        stmt = select(Home).order_by(Home.id)
        if city:
            stmt = stmt.where(func.lower(Home.city) == city.strip().lower())
        return list(self.session.scalars(stmt).all())
