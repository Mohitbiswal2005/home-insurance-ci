from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.orm import Session, sessionmaker

from insurance.schemas.registration import HomeCreate, OwnerCreate
from insurance.services import BusinessRuleError
from insurance.services.registration_service import RegistrationService

registration_bp = Blueprint("registration", __name__)


def _get_session_factory() -> sessionmaker[Session]:
    return current_app.config["SESSION_FACTORY"]


def _get_json_body() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise BusinessRuleError("Request body must be a valid JSON object.")
    return body


def _require_positive_id(value: int, field_name: str) -> None:
    if value <= 0:
        raise BusinessRuleError(f"{field_name} must be a positive integer.")


@registration_bp.post("/owners")
def create_owner():
    payload = OwnerCreate.model_validate(_get_json_body())
    with _get_session_factory()() as session:
        service = RegistrationService(session)
        owner = service.register_owner(payload)
    return jsonify(owner.model_dump(mode="json")), 201


@registration_bp.post("/owners/<int:owner_id>/homes")
def create_home(owner_id: int):
    _require_positive_id(owner_id, "owner_id")
    payload = HomeCreate.model_validate(_get_json_body())
    with _get_session_factory()() as session:
        service = RegistrationService(session)
        home = service.register_home(owner_id, payload)
    return jsonify(home.model_dump(mode="json")), 201


@registration_bp.get("/owners/<int:owner_id>")
def get_owner(owner_id: int):
    _require_positive_id(owner_id, "owner_id")
    with _get_session_factory()() as session:
        service = RegistrationService(session)
        owner = service.get_owner_summary(owner_id)
    return jsonify(owner.model_dump(mode="json")), 200


@registration_bp.get("/homes")
def list_homes():
    city = request.args.get("city")
    with _get_session_factory()() as session:
        service = RegistrationService(session)
        homes = service.list_homes(city=city)
    return jsonify([home.model_dump(mode="json") for home in homes]), 200
