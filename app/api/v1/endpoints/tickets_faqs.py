from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.v1.deps import get_current_user, require_admin
from app.models.models import User
from app.schemas.schemas import (
    TicketCreate, TicketUpdate, TicketResponse,
    FAQCreate, FAQUpdate, FAQResponse, MessageResponse
)
from app.services.services import TicketService, FAQService

# ─────────────────────────── Tickets ───────────────────────────

tickets_router = APIRouter(prefix="/tickets", tags=["🎫 Tickets de Suporte"])


@tickets_router.post(
    "/",
    response_model=TicketResponse,
    status_code=201,
    summary="Criar ticket",
    description="Abre um chamado de suporte, geralmente criado automaticamente fora do horário comercial.",
)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    return TicketService(db).create(**payload.model_dump(exclude_none=True))


@tickets_router.get(
    "/",
    response_model=List[TicketResponse],
    summary="Listar tickets",
)
def list_tickets(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return TicketService(db).list_all(skip=skip, limit=limit)


@tickets_router.get(
    "/{ticket_id}",
    response_model=TicketResponse,
    summary="Buscar ticket por ID",
)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return TicketService(db).get_or_raise(ticket_id)


@tickets_router.patch(
    "/{ticket_id}",
    response_model=TicketResponse,
    summary="Atualizar ticket",
)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return TicketService(db).update(ticket_id, **payload.model_dump(exclude_none=True))


@tickets_router.delete(
    "/{ticket_id}",
    response_model=MessageResponse,
    summary="Excluir ticket",
)
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    TicketService(db).delete(ticket_id)
    return {"message": f"Ticket {ticket_id} excluído com sucesso."}


# ─────────────────────────── FAQ ───────────────────────────

faq_router = APIRouter(prefix="/faqs", tags=["❓ FAQ"])


@faq_router.post(
    "/",
    response_model=FAQResponse,
    status_code=201,
    summary="Criar FAQ (admin)",
)
def create_faq(
    payload: FAQCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return FAQService(db).create(**payload.model_dump(), created_by_id=current_user.id)


@faq_router.get(
    "/",
    response_model=List[FAQResponse],
    summary="Listar FAQs",
    description="Retorna FAQs ativas. Público.",
)
def list_faqs(
    only_active: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return FAQService(db).list_all(skip=skip, limit=limit, only_active=only_active)


@faq_router.get(
    "/{faq_id}",
    response_model=FAQResponse,
    summary="Buscar FAQ por ID",
)
def get_faq(faq_id: int, db: Session = Depends(get_db)):
    return FAQService(db).get_or_raise(faq_id)


@faq_router.patch(
    "/{faq_id}",
    response_model=FAQResponse,
    summary="Atualizar FAQ",
)
def update_faq(
    faq_id: int,
    payload: FAQUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return FAQService(db).update(faq_id, **payload.model_dump(exclude_none=True))


@faq_router.delete(
    "/{faq_id}",
    response_model=MessageResponse,
    summary="Excluir FAQ",
)
def delete_faq(
    faq_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    FAQService(db).delete(faq_id)
    return {"message": f"FAQ {faq_id} excluída com sucesso."}