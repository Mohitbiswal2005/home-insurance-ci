from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from insurance.models import Home, Homeowner, Policy


class PolicyRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_policy_by_id(self, policy_id: int) -> Policy | None:
        stmt = (
            select(Policy)
            .options(joinedload(Policy.home).joinedload(Home.owner))
            .where(Policy.id == policy_id)
        )
        return self.session.scalar(stmt)

    def get_policy_by_number(self, policy_number: str) -> Policy | None:
        stmt = select(Policy).where(Policy.policy_number == policy_number)
        return self.session.scalar(stmt)

    def get_active_policy_for_home(self, home_id: int) -> Policy | None:
        stmt = select(Policy).where(
            Policy.home_id == home_id,
            Policy.status == "ACTIVE",
        )
        return self.session.scalar(stmt)

    def get_active_policy_map_for_owner(self, owner_id: int) -> dict[int, str]:
        stmt = (
            select(Policy.home_id, Policy.policy_number)
            .join(Home, Policy.home_id == Home.id)
            .where(Home.owner_id == owner_id, Policy.status == "ACTIVE")
        )
        return {home_id: number for home_id, number in self.session.execute(stmt)}

    def create_policy(
        self,
        home_id: int,
        policy_number: str,
        sum_insured: Decimal,
        annual_premium: Decimal,
        status: str = "ACTIVE",
    ) -> Policy:
        policy = Policy(
            home_id=home_id,
            policy_number=policy_number,
            sum_insured=sum_insured,
            annual_premium=annual_premium,
            status=status,
        )
        self.session.add(policy)
        self.session.flush()
        return policy

    def list_policies(
        self,
        owner_id: int | None = None,
        status: str | None = None,
    ) -> list[Policy]:
        stmt = (
            select(Policy)
            .join(Home, Policy.home_id == Home.id)
            .join(Homeowner, Home.owner_id == Homeowner.id)
            .options(joinedload(Policy.home).joinedload(Home.owner))
            .order_by(Policy.id)
        )
        if owner_id is not None:
            stmt = stmt.where(Home.owner_id == owner_id)
        if status is not None:
            stmt = stmt.where(Policy.status == status)
        return list(self.session.scalars(stmt).all())

    def list_active_policy_summaries(self) -> list[tuple[str, str, str, Decimal]]:
        stmt = (
            select(
                Homeowner.name,
                Home.city,
                Policy.policy_number,
                Policy.annual_premium,
            )
            .join(Home, Policy.home_id == Home.id)
            .join(Homeowner, Home.owner_id == Homeowner.id)
            .where(Policy.status == "ACTIVE")
            .order_by(Policy.id)
        )
        return [
            (name, city, number, premium)
            for name, city, number, premium in self.session.execute(stmt).all()
        ]
