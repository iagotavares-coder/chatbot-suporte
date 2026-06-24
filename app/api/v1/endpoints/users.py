from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.v1.deps import get_current_user, require_admin
from app.models.models import User
from app.schemas.schemas import UserCreate, UserUpdate, UserResponse, MessageResponse
from app.services.services import UserService

router = APIRouter(prefix="/users", tags=["👤 Usuários"])


@router.post(
    "/",
    response_model=UserResponse,
    status_code=201,
    summary="Criar usuário (admin)",
    description="Cadastra um novo usuário administrador ou atendente. Requer perfil ADMIN.",
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return UserService(db).create(
        name=payload.name, email=payload.email,
        password=payload.password, role=payload.role
    )


@router.get(
    "/",
    response_model=List[UserResponse],
    summary="Listar usuários",
    description="Retorna todos os usuários cadastrados. Requer autenticação.",
)
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return UserService(db).list_all(skip=skip, limit=limit)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Perfil do usuário logado",
)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Buscar usuário por ID",
)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return UserService(db).get_or_raise(user_id)


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Atualizar usuário",
)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return UserService(db).update(user_id, **payload.model_dump(exclude_none=True))


@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="Excluir usuário",
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    UserService(db).delete(user_id)
    return {"message": f"Usuário {user_id} excluído com sucesso."}