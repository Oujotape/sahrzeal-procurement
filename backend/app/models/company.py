from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Company(TimestampMixin, Base):
    """Empresa (tenant). Todo dado de negócio pertence a uma empresa."""

    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    cnpj: Mapped[str] = mapped_column(String(18), unique=True, nullable=False)
    # Todos os dados de demonstração são fictícios e marcados como tal.
    is_fictional: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
