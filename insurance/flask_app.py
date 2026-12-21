import json

from flask import Flask, jsonify
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from insurance.config.database import get_default_session_factory
from insurance.routes.registration_routes import registration_bp
from insurance.services import BusinessRuleError, ConflictError, NotFoundError


def create_app(session_factory: sessionmaker[Session] | None = None) -> Flask:
    app = Flask(__name__)
    app.json.sort_keys = False
    app.config["SESSION_FACTORY"] = session_factory or get_default_session_factory()
    app.register_blueprint(registration_bp)

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError):
        return jsonify({"detail": json.loads(exc.json())}), 422

    @app.errorhandler(BusinessRuleError)
    def handle_business_rule_error(exc: BusinessRuleError):
        return jsonify({"detail": str(exc)}), 422

    @app.errorhandler(NotFoundError)
    def handle_not_found_error(exc: NotFoundError):
        return jsonify({"detail": str(exc)}), 404

    @app.errorhandler(ConflictError)
    def handle_conflict_error(exc: ConflictError):
        return jsonify({"detail": str(exc)}), 409

    @app.errorhandler(SQLAlchemyError)
    def handle_db_error(_exc: SQLAlchemyError):
        return jsonify({"detail": "Database operation failed."}), 500

    return app
