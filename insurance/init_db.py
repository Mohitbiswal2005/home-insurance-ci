from insurance.config.database import create_db_engine
from insurance.models import Base


def init_db(database_url: str | None = None) -> None:
    engine = create_db_engine(database_url)
    try:
        Base.metadata.create_all(bind=engine)
    finally:
        engine.dispose()


if __name__ == "__main__":
    init_db()
