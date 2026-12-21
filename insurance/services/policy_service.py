from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from insurance.models import Policy
from insurance.repositories.policy_repository import PolicyRepository
from insurance.repositories.registration_repository import RegistrationRepository
from insurance.schemas.policy import PolicyCreate, PolicyDetailRead, PolicyRead
from insurance.services import BusinessRuleError, ConflictError, NotFoundError

PREMIUM_RATE = Decimal("0.003")
MINIMUM_PREMIUM = Decimal("1000.00")
TWO_PLACES = Decimal("0.01")


def calculate_annual_premium(sum_insured: Decimal) -> Decimal:
    calculated = (sum_insured * PREMIUM_RATE).quantize(
        TWO_PLACES,
        rounding=ROUND_HALF_UP,
    )
    return max(calculated, MINIMUM_PREMIUM)


class PolicyService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.registration_repo = RegistrationRepository(session)
        self.policy_repo = PolicyRepository(session)

    def issue_policy(self, home_id: int, payload: PolicyCreate) -> PolicyRead:
        home = self.registration_repo.get_home_by_id(home_id)
        if home is None:
            raise NotFoundError(f"Home {home_id} not found.")

        if payload.sum_insured > home.rebuild_value:
            raise BusinessRuleError("sum_insured cannot exceed the home rebuild_value.")

        if self.policy_repo.get_policy_by_number(payload.policy_number) is not None:
            raise ConflictError("Policy number already exists.")

        if self.policy_repo.get_active_policy_for_home(home_id) is not None:
            raise ConflictError("Home already has an active policy.")

        annual_premium = calculate_annual_premium(payload.sum_insured)
        try:
            policy = self.policy_repo.create_policy(
                home_id=home_id,
                policy_number=payload.policy_number,
                sum_insured=payload.sum_insured,
                annual_premium=annual_premium,
                status="ACTIVE",
            )
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise ConflictError("Policy number already exists.") from exc
        except Exception:
            self.session.rollback()
            raise
        return PolicyRead.model_validate(policy)

    def get_policy(self, policy_id: int) -> PolicyDetailRead:
        policy = self.policy_repo.get_policy_by_id(policy_id)
        if policy is None:
            raise NotFoundError(f"Policy {policy_id} not found.")
        return self._to_detail(policy)

    def list_policies(
        self,
        owner_id: int | None = None,
        status: str | None = None,
    ) -> list[PolicyDetailRead]:
        policies = self.policy_repo.list_policies(owner_id=owner_id, status=status)
        return [self._to_detail(policy) for policy in policies]

    def cancel_policy(self, policy_id: int) -> PolicyRead:
        policy = self.policy_repo.get_policy_by_id(policy_id)
        if policy is None:
            raise NotFoundError(f"Policy {policy_id} not found.")

        if policy.status == "CANCELLED":
            raise ConflictError("Policy is already cancelled.")

        try:
            policy.status = "CANCELLED"
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return PolicyRead.model_validate(policy)

    @staticmethod
    def _to_detail(policy: Policy) -> PolicyDetailRead:
        return PolicyDetailRead(
            id=policy.id,
            home_id=policy.home_id,
            policy_number=policy.policy_number,
            sum_insured=policy.sum_insured,
            annual_premium=policy.annual_premium,
            status=policy.status,
            city=policy.home.city,
            owner_name=policy.home.owner.name,
        )
