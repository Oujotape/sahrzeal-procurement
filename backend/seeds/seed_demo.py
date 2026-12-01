"""Cria empresas e usuários FICTÍCIOS para demonstração. Idempotente.

Uso (dentro de backend/):  python -m seeds.seed_demo

As senhas abaixo são apenas para o ambiente de demonstração local.
Nunca use este script nem estas senhas em produção.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_session_factory
from app.models import Company, Role, User

DEMO_PASSWORD = "demo-senha-123"

DEMO_COMPANIES = [
    {"name": "Empresa Demo Alfa (fictícia)", "cnpj": "00.000.000/0001-01"},
    {"name": "Empresa Demo Beta (fictícia)", "cnpj": "00.000.000/0002-02"},
]

DEMO_USERS = [
    ("alfa", "admin@alfa.demo", "Ana Admin", Role.ADMIN),
    ("alfa", "solicitante@alfa.demo", "Sérgio Solicitante", Role.REQUESTER),
    ("alfa", "comprador@alfa.demo", "Clara Compradora", Role.BUYER),
    ("alfa", "aprovador@alfa.demo", "Paulo Aprovador", Role.APPROVER),
    ("beta", "admin@beta.demo", "Beto Admin", Role.ADMIN),
]


def seed(db: Session) -> None:
    companies: dict[str, Company] = {}
    for key, data in zip(("alfa", "beta"), DEMO_COMPANIES, strict=True):
        company = db.scalar(select(Company).where(Company.cnpj == data["cnpj"]))
        if company is None:
            company = Company(name=data["name"], cnpj=data["cnpj"], is_fictional=True)
            db.add(company)
            db.flush()
        companies[key] = company

    for company_key, email, full_name, role in DEMO_USERS:
        if db.scalar(select(User).where(User.email == email)) is None:
            db.add(
                User(
                    company_id=companies[company_key].id,
                    email=email,
                    full_name=full_name,
                    password_hash=hash_password(DEMO_PASSWORD),
                    role=role.value,
                )
            )
    db.commit()


if __name__ == "__main__":
    with get_session_factory()() as session:
        seed(session)
    print("Dados de demonstração (fictícios) criados.")
    print(f"Login de exemplo: admin@alfa.demo / {DEMO_PASSWORD}")
