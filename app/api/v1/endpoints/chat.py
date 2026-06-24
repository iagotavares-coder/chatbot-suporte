from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.v1.deps import get_current_user
from app.models.models import User
from app.schemas.schemas import (
    IdentifyClientRequest, SendMessageRequest, RateSessionRequest,
    ChatMessageResponse, ChatSessionResponse, MessageResponse, WeeklyMetrics
)
from app.services.services import ChatService

router = APIRouter(prefix="/chat", tags=["💬 Chatbot"])


@router.post(
    "/start",
    summary="Iniciar sessão de atendimento",
    description=(
        "Cria uma nova sessão de chat e retorna a mensagem de boas-vindas do bot. "
        "Público — não requer autenticação."
    ),
)
def start_session(db: Session = Depends(get_db)):
    session, message = ChatService(db).start_session()
    return {"session_id": session.id, "message": message}


@router.post(
    "/identify",
    summary="Identificar cliente",
    description=(
        "Valida CPF ou número do pedido. "
        "**RN02**: encerra após 3 tentativas inválidas. "
        "**RNF02**: CPF exibido mascarado."
    ),
)
def identify_client(
    payload: IdentifyClientRequest,
    session_id: int = Query(..., description="ID da sessão iniciada em /chat/start"),
    db: Session = Depends(get_db),
):
    session, message = ChatService(db).identify_client(
        session_id=session_id, identifier=payload.identifier
    )
    return {"session_id": session.id, "status": session.status, "message": message}


@router.post(
    "/message",
    summary="Enviar mensagem",
    description=(
        "Processa a escolha do menu ou resposta do cliente. "
        "**RF02**: menu de opções. **RF03**: consulta de pedido. "
        "**RF04**: transbordo. **RN01**: bloqueio por inadimplência. "
        "**RN03**: horário comercial. **RN04**: ticket fora do horário. "
        "**RN05**: timeout de sessão."
    ),
)
def send_message(
    payload: SendMessageRequest,
    db: Session = Depends(get_db),
):
    session, message = ChatService(db).send_message(
        session_id=payload.session_id,
        content=payload.content,
        contact_reason=payload.contact_reason,
    )
    return {"session_id": session.id, "status": session.status, "message": message}


@router.post(
    "/rate",
    response_model=MessageResponse,
    summary="Avaliar atendimento",
    description="Registra nota de satisfação (1.0 a 5.0) ao fim do atendimento.",
)
def rate_session(payload: RateSessionRequest, db: Session = Depends(get_db)):
    msg = ChatService(db).rate_session(payload.session_id, payload.score)
    return {"message": msg}


@router.get(
    "/sessions",
    response_model=List[ChatSessionResponse],
    summary="Listar sessões (admin)",
    description="Lista todas as sessões de atendimento. Requer autenticação.",
)
def list_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return ChatService(db).chat_repo.list_sessions(skip=skip, limit=limit) if False else \
        ChatService(db).chat_repo.list_sessions(skip=skip, limit=limit)


@router.get(
    "/sessions/{session_id}/messages",
    response_model=List[ChatMessageResponse],
    summary="Histórico de mensagens",
    description="Retorna o histórico completo de mensagens de uma sessão.",
)
def get_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return ChatService(db).get_messages(session_id)


@router.get(
    "/dashboard/metrics",
    response_model=WeeklyMetrics,
    summary="Métricas semanais",
    description=(
        "Retorna indicadores da semana: total de atendimentos, taxa de resolução do bot, "
        "quantidade de transbordos e nota média de satisfação. **RN06**: dados consolidados."
    ),
)
def get_metrics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return ChatService(db).get_metrics()