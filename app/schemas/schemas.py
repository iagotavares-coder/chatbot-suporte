from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, field_validator
import re

from app.models.models import (
    UserRole, OrderStatus, SessionStatus,
    TicketStatus, ContactReason
)


# ─────────────────────────── Auth ───────────────────────────

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)

    model_config = {"json_schema_extra": {"example": {"email": "admin@chatbot.com", "password": "admin123"}}}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ─────────────────────────── User ───────────────────────────

class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: UserRole = UserRole.SUPPORT

    model_config = {"json_schema_extra": {"example": {
        "name": "Administrador Sistema", "email": "admin@chatbot.com",
        "password": "admin123", "role": "ADMIN"
    }}}


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────── Client ───────────────────────────

class ClientCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    cpf: str = Field(..., min_length=11, max_length=14)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    has_financial_pending: bool = False

    @field_validator("cpf")
    @classmethod
    def validate_cpf(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if len(digits) != 11:
            raise ValueError("CPF deve conter exatamente 11 dígitos.")
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"

    model_config = {"json_schema_extra": {"example": {
        "name": "João da Silva", "cpf": "123.456.789-00",
        "email": "joao@email.com", "phone": "(61) 99999-0000",
        "has_financial_pending": False
    }}}


class ClientUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    has_financial_pending: Optional[bool] = None
    is_active: Optional[bool] = None


class ClientResponse(BaseModel):
    id: int
    name: str
    cpf: str
    email: Optional[str]
    phone: Optional[str]
    has_financial_pending: bool
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────── Order ───────────────────────────

class OrderCreate(BaseModel):
    client_id: int
    description: Optional[str] = None
    total_value: float = Field(..., ge=0)
    status: OrderStatus = OrderStatus.PENDING

    model_config = {"json_schema_extra": {"example": {
        "client_id": 1, "description": "Notebook Dell Inspiron",
        "total_value": 3500.00, "status": "PENDING"
    }}}


class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    description: Optional[str] = None
    total_value: Optional[float] = Field(None, ge=0)


class OrderResponse(BaseModel):
    id: int
    order_number: str
    client_id: int
    status: OrderStatus
    description: Optional[str]
    total_value: float
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────── Chat ───────────────────────────

class IdentifyClientRequest(BaseModel):
    """RF01 – Saudação e Identificação: CPF ou número do pedido."""
    identifier: str = Field(..., description="CPF (xxx.xxx.xxx-xx) ou número do pedido (ORD-XXXXXX)")

    model_config = {"json_schema_extra": {"example": {"identifier": "123.456.789-00"}}}


class SendMessageRequest(BaseModel):
    session_id: int
    content: str = Field(..., min_length=1, max_length=2000)
    contact_reason: Optional[ContactReason] = None

    model_config = {"json_schema_extra": {"example": {
        "session_id": 1, "content": "1", "contact_reason": "ORDER_STATUS"
    }}}


class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    sender: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionResponse(BaseModel):
    id: int
    client_id: Optional[int]
    status: SessionStatus
    contact_reason: Optional[ContactReason]
    identification_attempts: int
    started_at: datetime
    last_interaction_at: datetime
    satisfaction_score: Optional[float]

    model_config = {"from_attributes": True}


class RateSessionRequest(BaseModel):
    session_id: int
    score: float = Field(..., ge=1.0, le=5.0, description="Nota de 1.0 a 5.0")


# ─────────────────────────── Ticket ───────────────────────────

class TicketCreate(BaseModel):
    session_id: Optional[int] = None
    client_id: Optional[int] = None
    subject: str = Field(..., min_length=5, max_length=255)
    description: str = Field(..., min_length=10)


class TicketUpdate(BaseModel):
    status: Optional[TicketStatus] = None
    subject: Optional[str] = None
    description: Optional[str] = None


class TicketResponse(BaseModel):
    id: int
    session_id: Optional[int]
    client_id: Optional[int]
    subject: str
    description: str
    status: TicketStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────── FAQ ───────────────────────────

class FAQCreate(BaseModel):
    question: str = Field(..., min_length=5, max_length=500)
    answer: str = Field(..., min_length=5)
    category: Optional[str] = Field(None, max_length=100)

    model_config = {"json_schema_extra": {"example": {
        "question": "Qual o prazo de entrega?",
        "answer": "O prazo de entrega é de 5 a 10 dias úteis.",
        "category": "Entrega"
    }}}


class FAQUpdate(BaseModel):
    question: Optional[str] = Field(None, min_length=5, max_length=500)
    answer: Optional[str] = Field(None, min_length=5)
    category: Optional[str] = None
    is_active: Optional[bool] = None


class FAQResponse(BaseModel):
    id: int
    question: str
    answer: str
    category: Optional[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────── Dashboard ───────────────────────────

class WeeklyMetrics(BaseModel):
    week_start: str
    week_end: str
    total_sessions: int
    resolved_by_bot: int
    transferred_to_human: int
    timed_out: int
    bot_resolution_rate: float
    average_satisfaction: Optional[float]
    total_tickets: int
    open_tickets: int


# ─────────────────────────── Common ───────────────────────────

class MessageResponse(BaseModel):
    message: str


class PaginatedResponse(BaseModel):
    total: int
    page: int
    size: int
    items: List