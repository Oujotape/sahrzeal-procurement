from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_roles
from app.db.session import get_db
from app.models.user import Role, User
from app.schemas.auth import UserRead

router = APIRouter(prefix="/users", tags=["users"])

require_admin = require_roles(Role.ADMIN)


@router.get("", response_model=list[UserRead])
def list_users(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[User]:
    """Lista usuários da empresa do administrador. Nunca de outras empresas."""
    stmt = select(User).where(User.company_id == admin.company_id).order_by(User.id)
    return list(db.scalars(stmt))
