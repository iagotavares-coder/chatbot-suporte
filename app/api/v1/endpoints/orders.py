from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.v1.deps import get_current_user, require_admin
from app.models.models import User
from app.schemas.schemas import OrderCreate, OrderUpdate, OrderResponse, MessageResponse
from app.services.services import OrderService

router = APIRouter(prefix="/orders", tags=["📦 Pedidos"])


@router.post(
    "/",
    response_model=OrderResponse,
    status_code=201,
    summary="Criar pedido",
    description=(
        "Cria um pedido para o cliente. "
        "**RN01**: clientes com pendência financeira não podem ter novo pedido ativo."
    ),
)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return OrderService(db).create(
        client_id=payload.client_id,
        description=payload.description,
        total_value=payload.total_value,
        status=payload.status,
    )


@router.get(
    "/",
    response_model=List[OrderResponse],
    summary="Listar todos os pedidos",
)
def list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return OrderService(db).list_all(skip=skip, limit=limit)


@router.get(
    "/client/{client_id}",
    response_model=List[OrderResponse],
    summary="Listar pedidos de um cliente",
)
def list_orders_by_client(
    client_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return OrderService(db).list_by_client(client_id)


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Buscar pedido por ID",
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return OrderService(db).get_or_raise(order_id)


@router.patch(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Atualizar pedido",
)
def update_order(
    order_id: int,
    payload: OrderUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return OrderService(db).update(order_id, **payload.model_dump(exclude_none=True))


@router.delete(
    "/{order_id}",
    response_model=MessageResponse,
    summary="Excluir pedido",
)
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    OrderService(db).delete(order_id)
    return {"message": f"Pedido {order_id} excluído com sucesso."}