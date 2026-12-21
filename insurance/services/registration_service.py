from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from insurance.repositories.policy_repository import PolicyRepository
from insurance.repositories.registration_repository import RegistrationRepository
from insurance.schemas.registration import (
    HomeCreate,
    HomeRead,
    HomeSummaryRead,
    OwnerCreate,
    OwnerDetailRead,
    OwnerRead,
)
from insurance.services import ConflictError, NotFoundError


class RegistrationService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.registration_repo = RegistrationRepository(session)
        self.policy_repo = PolicyRepository(session)

    def register_owner(self, payload: OwnerCreate) -> OwnerRead:
        if self.registration_repo.get_owner_by_email(payload.email) is not None:
            raise ConflictError("An owner with this email already exists.")
        try:
            owner = self.registration_repo.create_owner(payload.name, payload.email)
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise ConflictError("An owner with this email already exists.") from exc
        except Exception:
            self.session.rollback()
            raise
        return OwnerRead.model_validate(owner)

    def register_home(self, owner_id: int, payload: HomeCreate) -> HomeRead:
        if self.registration_repo.get_owner_by_id(owner_id) is None:
            raise NotFoundError(f"Owner {owner_id} not found.")
        try:
            home = self.registration_repo.create_home(
                owner_id=owner_id,
                address=payload.address,
                city=payload.city,
                rebuild_value=payload.rebuild_value,
            )
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return HomeRead.model_validate(home)

    def get_owner_summary(self, owner_id: int) -> OwnerDetailRead:
        owner = self.registration_repo.get_owner_by_id(owner_id)
        if owner is None:
            raise NotFoundError(f"Owner {owner_id} not found.")

        homes = self.registration_repo.list_homes_by_owner(owner_id)
        active_policies = self.policy_repo.get_active_policy_map_for_owner(owner_id)
        home_summaries = [
            HomeSummaryRead(
                id=home.id,
                address=home.address,
                city=home.city,
                rebuild_value=home.rebuild_value,
                active_policy_number=active_policies.get(home.id),
            )
            for home in homes
        ]
        return OwnerDetailRead(
            id=owner.id,
            name=owner.name,
            email=owner.email,
            homes=home_summaries,
        )

    def list_homes(self, city: str | None = None) -> list[HomeRead]:
        homes = self.registration_repo.list_homes(city=city)
        return [HomeRead.model_validate(home) for home in homes]
