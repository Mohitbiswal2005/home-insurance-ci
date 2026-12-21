from collections.abc import Generator
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from insurance.config.database import get_default_session_factory
from insurance.schemas.policy import (
    PolicyCreate,
    PolicyDetailRead,
    PolicyRead,
    PolicyStatus,
)
from insurance.services.policy_service import PolicyService

policy_router = APIRouter(tags=["policies"])


def get_db_session() -> Generator[Session, None, None]:
    session_factory = get_default_session_factory()
    with session_factory() as session:
        yield session


@policy_router.post(
    "/homes/{home_id}/policies",
    response_model=PolicyRead,
    status_code=201,
    responses={
        404: {"description": "Home not found"},
        409: {"description": "Duplicate policy number or active policy exists"},
        422: {"description": "Validation error or sum insured exceeds rebuild value"},
    },
)
def issue_policy(
    home_id: Annotated[int, Path(gt=0)],
    payload: PolicyCreate,
    session: Annotated[Session, Depends(get_db_session)],
) -> PolicyRead:
    service = PolicyService(session)
    return service.issue_policy(home_id, payload)


@policy_router.get(
    "/policies/{policy_id}",
    response_model=PolicyDetailRead,
    status_code=200,
    responses={
        404: {"description": "Policy not found"},
        422: {"description": "Invalid policy_id"},
    },
)
def get_policy(
    policy_id: Annotated[int, Path(gt=0)],
    session: Annotated[Session, Depends(get_db_session)],
) -> PolicyDetailRead:
    service = PolicyService(session)
    return service.get_policy(policy_id)


@policy_router.get(
    "/policies",
    response_model=list[PolicyDetailRead],
    status_code=200,
    responses={
        422: {"description": "Invalid filter parameter"},
    },
)
def list_policies(
    session: Annotated[Session, Depends(get_db_session)],
    owner_id: Annotated[int | None, Query(gt=0)] = None,
    status: PolicyStatus | None = None,
) -> list[PolicyDetailRead]:
    service = PolicyService(session)
    return service.list_policies(owner_id=owner_id, status=status)


@policy_router.patch(
    "/policies/{policy_id}/cancel",
    response_model=PolicyRead,
    status_code=200,
    responses={
        404: {"description": "Policy not found"},
        409: {"description": "Policy is already cancelled"},
        422: {"description": "Invalid policy_id"},
    },
)
def cancel_policy(
    policy_id: Annotated[int, Path(gt=0)],
    session: Annotated[Session, Depends(get_db_session)],
) -> PolicyRead:
    service = PolicyService(session)
    return service.cancel_policy(policy_id)
