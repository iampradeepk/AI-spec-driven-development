from sqlalchemy.engine import make_url

from app.core.config import get_settings


def pytest_sessionstart() -> None:
    database_name = make_url(get_settings().database_url).database
    if database_name != "specdriven_test":
        raise RuntimeError(
            "Refusing to run destructive integration tests outside the specdriven_test database"
        )
