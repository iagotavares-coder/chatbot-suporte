"""
Repository Layer — responsible for all direct database operations.
Following the Repository Pattern for Clean Architecture.
"""
from datetime import datetime, timezone
from typing import Optional, List
import random
import string

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.models import (
    User, Client, Order, ChatSession, ChatMessage,
    SupportTicket, FAQ, SessionStatus, OrderStatus
)
from app.core.security import get_password_hash


def _utcnow():
    return datetime.now(timezone.utc)


# ─────────────────────────── User Repository ───────────────────────────

class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        return self.db.query(User).filter(User.id == user_id).first()

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()

    def list_all(self, skip: int = 0, limit: int = 50) -> List[User]:
        return self.db.query(User).offset(skip).limit(limit).all()

    def count(self) -> int:
        return self.db.query(func.count(User.id)).scalar()

    def create(self, name: str, email: str, password: str, role) -> User:
        user = User(
            name=name,
            email=email,
            hashed_password=get_password_hash(password),
            role=role,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user: User, **kwargs) -> User:
        if "password" in kwargs:
            kwargs["hashed_password"] = get_password_hash(kwargs.pop("password"))
        for key, value in kwargs.items():
            if value is not None and hasattr(user, key):
                setattr(user, key, value)
        user.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete(self, user: User) -> None:
        self.db.delete(user)
        self.db.commit()


# ─────────────────────────── Client Repository ───────────────────────────

class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, client_id: int) -> Optional[Client]:
        return self.db.query(Client).filter(Client.id == client_id).first()

    def get_by_cpf(self, cpf: str) -> Optional[Client]:
        return self.db.query(Client).filter(Client.cpf == cpf).first()

    def list_all(self, skip: int = 0, limit: int = 50) -> List[Client]:
        return self.db.query(Client).offset(skip).limit(limit).all()

    def count(self) -> int:
        return self.db.query(func.count(Client.id)).scalar()

    def create(self, **kwargs) -> Client:
        client = Client(**kwargs)
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client

    def update(self, client: Client, **kwargs) -> Client:
        for key, value in kwargs.items():
            if value is not None and hasattr(client, key):
                setattr(client, key, value)
        client.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(client)
        return client

    def delete(self, client: Client) -> None:
        self.db.delete(client)
        self.db.commit()


# ─────────────────────────── Order Repository ───────────────────────────

class OrderRepository:
    def __init__(self, db: Session):
        self.db = db

    def _generate_order_number(self) -> str:
        suffix = "".join(random.choices(string.digits, k=6))
        return f"ORD-{suffix}"

    def get_by_id(self, order_id: int) -> Optional[Order]:
        return self.db.query(Order).filter(Order.id == order_id).first()

    def get_by_order_number(self, order_number: str) -> Optional[Order]:
        return self.db.query(Order).filter(Order.order_number == order_number).first()

    def list_by_client(self, client_id: int) -> List[Order]:
        return self.db.query(Order).filter(Order.client_id == client_id).all()

    def list_all(self, skip: int = 0, limit: int = 50) -> List[Order]:
        return self.db.query(Order).offset(skip).limit(limit).all()

    def count(self) -> int:
        return self.db.query(func.count(Order.id)).scalar()

    def create(self, client_id: int, description: str, total_value: float, status) -> Order:
        order = Order(
            order_number=self._generate_order_number(),
            client_id=client_id,
            description=description,
            total_value=total_value,
            status=status,
        )
        self.db.add(order)
        self.db.commit()
        self.db.refresh(order)
        return order

    def update(self, order: Order, **kwargs) -> Order:
        for key, value in kwargs.items():
            if value is not None and hasattr(order, key):
                setattr(order, key, value)
        order.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(order)
        return order

    def delete(self, order: Order) -> None:
        self.db.delete(order)
        self.db.commit()


# ─────────────────────────── Chat Repository ───────────────────────────

class ChatRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_session(self, client_id: Optional[int] = None) -> ChatSession:
        session = ChatSession(client_id=client_id)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session(self, session_id: int) -> Optional[ChatSession]:
        return self.db.query(ChatSession).filter(ChatSession.id == session_id).first()

    def list_sessions(self, skip: int = 0, limit: int = 50) -> List[ChatSession]:
        return self.db.query(ChatSession).order_by(ChatSession.started_at.desc()).offset(skip).limit(limit).all()

    def update_session(self, session: ChatSession, **kwargs) -> ChatSession:
        for key, value in kwargs.items():
            if hasattr(session, key):
                setattr(session, key, value)
        self.db.commit()
        self.db.refresh(session)
        return session

    def add_message(self, session_id: int, sender: str, content: str) -> ChatMessage:
        msg = ChatMessage(session_id=session_id, sender=sender, content=content)
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def get_messages(self, session_id: int) -> List[ChatMessage]:
        return (
            self.db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )

    def get_weekly_metrics(self) -> dict:
        from sqlalchemy import and_
        from datetime import timedelta

        now = _utcnow()
        week_start = now - timedelta(days=7)

        sessions = (
            self.db.query(ChatSession)
            .filter(ChatSession.started_at >= week_start)
            .all()
        )
        total = len(sessions)
        resolved = sum(1 for s in sessions if s.status == SessionStatus.CLOSED)
        transferred = sum(1 for s in sessions if s.status == SessionStatus.TRANSFERRED)
        timed_out = sum(1 for s in sessions if s.status == SessionStatus.TIMEOUT)
        scores = [s.satisfaction_score for s in sessions if s.satisfaction_score]
        avg_score = round(sum(scores) / len(scores), 2) if scores else None
        total_tickets = self.db.query(func.count(SupportTicket.id)).scalar()
        open_tickets = self.db.query(func.count(SupportTicket.id)).filter(
            SupportTicket.status.in_(["PENDING", "IN_PROGRESS"])
        ).scalar()

        return {
            "week_start": week_start.strftime("%Y-%m-%d"),
            "week_end": now.strftime("%Y-%m-%d"),
            "total_sessions": total,
            "resolved_by_bot": resolved,
            "transferred_to_human": transferred,
            "timed_out": timed_out,
            "bot_resolution_rate": round((resolved / total * 100), 1) if total else 0.0,
            "average_satisfaction": avg_score,
            "total_tickets": total_tickets,
            "open_tickets": open_tickets,
        }


# ─────────────────────────── Ticket Repository ───────────────────────────

class TicketRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **kwargs) -> SupportTicket:
        ticket = SupportTicket(**kwargs)
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def get_by_id(self, ticket_id: int) -> Optional[SupportTicket]:
        return self.db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()

    def list_all(self, skip: int = 0, limit: int = 50) -> List[SupportTicket]:
        return self.db.query(SupportTicket).order_by(SupportTicket.created_at.desc()).offset(skip).limit(limit).all()

    def update(self, ticket: SupportTicket, **kwargs) -> SupportTicket:
        for key, value in kwargs.items():
            if value is not None and hasattr(ticket, key):
                setattr(ticket, key, value)
        ticket.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def delete(self, ticket: SupportTicket) -> None:
        self.db.delete(ticket)
        self.db.commit()


# ─────────────────────────── FAQ Repository ───────────────────────────

class FAQRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, faq_id: int) -> Optional[FAQ]:
        return self.db.query(FAQ).filter(FAQ.id == faq_id).first()

    def list_active(self) -> List[FAQ]:
        return self.db.query(FAQ).filter(FAQ.is_active == True).all()

    def list_all(self, skip: int = 0, limit: int = 50) -> List[FAQ]:
        return self.db.query(FAQ).offset(skip).limit(limit).all()

    def create(self, **kwargs) -> FAQ:
        faq = FAQ(**kwargs)
        self.db.add(faq)
        self.db.commit()
        self.db.refresh(faq)
        return faq

    def update(self, faq: FAQ, **kwargs) -> FAQ:
        for key, value in kwargs.items():
            if value is not None and hasattr(faq, key):
                setattr(faq, key, value)
        faq.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(faq)
        return faq

    def delete(self, faq: FAQ) -> None:
        self.db.delete(faq)
        self.db.commit()