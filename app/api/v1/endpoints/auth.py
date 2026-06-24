from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.schemas import LoginRequest, TokenResponse
from app.services.services import AuthService

router = APIRouter(prefix="/auth", tags=["🔐 Autenticação"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login de usuário",
    description=(
        "Autentica um administrador ou atendente e retorna um JWT Bearer Token. "
        "**RF05** — Autenticação de Administrador."
    ),
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return AuthService(db).login(email=payload.email, password=payload.password)