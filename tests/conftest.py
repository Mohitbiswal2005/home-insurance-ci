from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from flask.testing import FlaskClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from insurance.config.database import create_db_engine
from insurance.fastapi_app import app as fastapi_app
from insurance.flask_app import create_app as create_flask_app
from insurance.models import Base
from insurance.routes.policy_routes import get_db_session


@pytest.fixture()
def db_engine(tmp_path: Path) -> Generator[Engine, None, None]:
    db_file = tmp_path / "test_home_insurance.db"
    engine = create_db_engine(f"sqlite+pysqlite:///{db_file}")
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def session_factory(db_engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def flask_client(
    session_factory: sessionmaker[Session],
) -> Generator[FlaskClient, None, None]:
    app = create_flask_app(session_factory=session_factory)
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture()
def fastapi_client(
    session_factory: sessionmaker[Session],
) -> Generator[TestClient, None, None]:
    def override_get_db_session() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    fastapi_app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        with TestClient(fastapi_app) as client:
            yield client
    finally:
        fastapi_app.dependency_overrides.clear()
