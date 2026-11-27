"""Test fixtures.

Tests run against a dedicated PostgreSQL database:

* `TEST_DATABASE_URL` selects it. When unset, the database named in
  `DATABASE_URL` gets a `_test` suffix and is created automatically if missing.
* The database is dropped and recreated once per test session, and every table
  is truncated after each test.

Never point `TEST_DATABASE_URL` at data you care about: it is wiped.
"""

import os
from collections.abc import Iterator

import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

# Read DATABASE_URL / TEST_DATABASE_URL from the project's .env (real environment
# variables still win). The application reads the same file through pydantic.
load_dotenv()


def _resolve_test_database_url() -> str:
    explicit = os.environ.get("TEST_DATABASE_URL", "").strip()

    if explicit:
        return explicit

    base = os.environ.get("DATABASE_URL", "").strip()

    if not base:
        pytest.exit(
            "DATABASE_URL یا TEST_DATABASE_URL تنظیم نشده است. فایل .env را از .env.example بسازید.",
            returncode=2,
        )

    parsed = make_url(base)

    if not parsed.database:
        pytest.exit("DATABASE_URL نام پایگاه داده ندارد.", returncode=2)

    return parsed.set(database=f"{parsed.database}_test").render_as_string(
        hide_password=False
    )


TEST_DATABASE_URL = _resolve_test_database_url()

# The application reads DATABASE_URL at import time; point it at the test
# database so no code path can reach the development database.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, select, text  # noqa: E402
from sqlalchemy.engine import Engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from backend.app.api.auth import (  # noqa: E402
    login_account_limiter,
    login_ip_limiter,
)
from backend.app.core.permissions import DEFAULT_ROLES  # noqa: E402
from backend.app.core.security import hash_password  # noqa: E402
from backend.app.db.session import Base, get_db  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.models.role import Role  # noqa: E402
from backend.app.models.user import User  # noqa: E402
from backend.app.services import auth as auth_service  # noqa: E402


def _ensure_database_exists(url: str) -> None:
    try:
        import psycopg
    except ImportError:  # pragma: no cover - psycopg is a project dependency
        return

    parsed = make_url(url)

    if parsed.get_backend_name() != "postgresql" or not parsed.database:
        return

    dsn = parsed.set(database="postgres").render_as_string(hide_password=False)
    dsn = dsn.replace("postgresql+psycopg://", "postgresql://")

    with psycopg.connect(dsn, autocommit=True) as connection:
        existing = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (parsed.database,),
        ).fetchone()

        if existing is None:
            connection.execute(f'CREATE DATABASE "{parsed.database}"')


try:
    _ensure_database_exists(TEST_DATABASE_URL)
except Exception as exc:  # pragma: no cover - depends on the environment
    pytest.exit(
        f"اتصال به پایگاه داده تست ممکن نشد ({exc}). PostgreSQL روشن است؟",
        returncode=2,
    )

engine: Engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)

TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture(scope="session", autouse=True)
def _prepare_database() -> Iterator[None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    yield


@pytest.fixture(autouse=True)
def _clean_database() -> Iterator[None]:
    yield

    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)

    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def _reset_rate_limiters() -> Iterator[None]:
    login_ip_limiter.clear()
    login_account_limiter.clear()

    yield


@pytest.fixture()
def db() -> Iterator[Session]:
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db: Session) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)


def _create_default_roles(db: Session) -> dict[str, Role]:
    for name, definition in DEFAULT_ROLES.items():
        db.add(
            Role(
                name=name,
                title=str(definition["title"]),
                description=str(definition["description"]),
                permissions=list(definition["permissions"]),
                is_system=bool(definition["is_system"]),
            )
        )

    db.commit()

    return {role.name: role for role in db.scalars(select(Role)).all()}


@pytest.fixture()
def roles(db: Session) -> dict[str, Role]:
    return _create_default_roles(db)


def _create_user(
    db: Session,
    *,
    role: Role,
    email: str | None = None,
    phone: str | None = None,
    password: str = "PanelPass123",
    full_name: str = "کاربر آزمایشی",
    is_superuser: bool = False,
) -> User:
    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        hashed_password=hash_password(password),
        role_id=role.id,
        is_active=True,
        is_verified=True,
        is_superuser=is_superuser,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def _auth_headers(db: Session, user: User) -> dict[str, str]:
    token, _ = auth_service.create_session(db, user)
    db.commit()

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_user(db: Session, roles: dict[str, Role]) -> User:
    return _create_user(
        db,
        role=roles["admin"],
        email="admin@example.com",
        full_name="مدیر آزمایشی",
        is_superuser=True,
    )


@pytest.fixture()
def admin_headers(db: Session, admin_user: User) -> dict[str, str]:
    return _auth_headers(db, admin_user)


@pytest.fixture()
def customer_user(db: Session, roles: dict[str, Role]) -> User:
    return _create_user(
        db,
        role=roles["customer"],
        phone="09121234567",
        full_name="مشتری آزمایشی",
    )


@pytest.fixture()
def customer_headers(db: Session, customer_user: User) -> dict[str, str]:
    return _auth_headers(db, customer_user)


@pytest.fixture()
def make_user(db: Session):
    """Factory for panel users with a specific role."""

    def factory(
        role: Role,
        *,
        email: str | None = None,
        phone: str | None = None,
        is_superuser: bool = False,
    ) -> User:
        return _create_user(
            db,
            role=role,
            email=email,
            phone=phone,
            is_superuser=is_superuser,
        )

    return factory


@pytest.fixture()
def headers_for(db: Session):
    def factory(user: User) -> dict[str, str]:
        return _auth_headers(db, user)

    return factory
