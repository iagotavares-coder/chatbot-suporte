from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.v1.deps import get_current_user, require_admin
from app.models.models import User
from app.schemas.schemas import ClientCreate, ClientUpdate, ClientResponse, MessageResponse
from app.services.services import ClientService

router = APIRouter(prefix="/clients", tags=["👤 Clientes"])


@router.post("/", response_model=ClientResponse, status_code=201, summary="Criar cliente")
def create_client(
    payload: ClientCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return ClientService(db).create(**payload.model_dump())


@router.get("/", response_model=List[ClientResponse], summary="Listar clientes")
def list_clients(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return ClientService(db).list_all(skip=skip, limit=limit)


@router.get("/{client_id}", response_model=ClientResponse, summary="Buscar cliente por ID")
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return ClientService(db).get_or_raise(client_id)


@router.patch("/{client_id}", response_model=ClientResponse, summary="Atualizar cliente")
def update_client(
    client_id: int,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return ClientService(db).update(client_id, **payload.model_dump(exclude_none=True))


@router.delete("/{client_id}", response_model=MessageResponse, summary="Excluir cliente")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    ClientService(db).delete(client_id)
    return {"message": f"Cliente {client_id} excluído com sucesso."}