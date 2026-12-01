"""Fixtures compartilhadas. Os testes de integração usam SQLite em memória.

As variáveis de ambiente são definidas ANTES de importar a aplicação, porque
`app.main` valida a configuração no import.
"""

import os

os.environ.setdefault("JWT_SECRET", "segredo-de-teste-com-mais-de-32-caracteres")
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, Company, Role, User  # noqa: E402

PASSWORD = "senha-de-teste-123"


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as session:
        yield session
    engine.dispose()


@pytest.fixture
def client(db_session: Session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_company(db_session: Session):
    counter = {"n": 0}

    def _make(name: str = "Empresa Teste") -> Company:
        counter["n"] += 1
        company = Company(name=name, cnpj=f"00.000.000/{counter['n']:04d}-00")
        db_session.add(company)
        db_session.commit()
        return company

    return _make


@pytest.fixture
def make_user(db_session: Session):
    def _make(
        company: Company, email: str, role: Role = Role.REQUESTER, is_active: bool = True
    ) -> User:
        user = User(
            company_id=company.id,
            email=email,
            full_name=email.split("@")[0],
            password_hash=hash_password(PASSWORD),
            role=role.value,
            is_active=is_active,
        )
        db_session.add(user)
        db_session.commit()
        return user

    return _make


@pytest.fixture
def login(client: TestClient):
    def _login(email: str, password: str = PASSWORD):
        return client.post("/api/v1/auth/login", json={"email": email, "password": password})

    return _login


@pytest.fixture
def auth_headers(login):
    def _headers(email: str) -> dict[str, str]:
        token = login(email).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _headers
