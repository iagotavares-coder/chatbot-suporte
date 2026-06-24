"""
Service Layer — all business logic and rules (RN01 to RN06).
Services depend on Repositories (never on DB directly).
"""
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    NotFoundException, UnauthorizedException, ConflictException,
    BusinessRuleException, SessionExpiredException, ForbiddenException
)
from app.core.security import verify_password, create_access_token, mask_cpf
from app.models.models import SessionStatus, TicketStatus, UserRole
from app.repositories.repositories import (
    UserRepository, ClientRepository, OrderRepository,
    ChatRepository, TicketRepository, FAQRepository
)


def _utcnow():
    return datetime.now(timezone.utc)


# ─────────────────────────── Auth Service ───────────────────────────

class AuthService:
    def __init__(self, db: Session):
        self.user_repo = UserRepository(db)

    def login(self, email: str, password: str) -> dict:
        user = self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise UnauthorizedException("E-mail ou senha incorretos.")
        if not user.is_active:
            raise ForbiddenException("Conta desativada. Contate o administrador.")

        token = create_access_token({"sub": str(user.id), "role": user.role.value})
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }


# ─────────────────────────── User Service ───────────────────────────

class UserService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def create(self, name: str, email: str, password: str, role):
        if self.repo.get_by_email(email):
            raise ConflictException(f"E-mail '{email}' já está cadastrado.")
        return self.repo.create(name=name, email=email, password=password, role=role)

    def get_or_raise(self, user_id: int):
        user = self.repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("Usuário", str(user_id))
        return user

    def list_all(self, skip: int = 0, limit: int = 50):
        return self.repo.list_all(skip=skip, limit=limit)

    def update(self, user_id: int, **kwargs):
        user = self.get_or_raise(user_id)
        if "email" in kwargs and kwargs["email"]:
            existing = self.repo.get_by_email(kwargs["email"])
            if existing and existing.id != user_id:
                raise ConflictException(f"E-mail '{kwargs['email']}' já está em uso.")
        return self.repo.update(user, **kwargs)

    def delete(self, user_id: int):
        user = self.get_or_raise(user_id)
        self.repo.delete(user)


# ─────────────────────────── Client Service ───────────────────────────

class ClientService:
    def __init__(self, db: Session):
        self.repo = ClientRepository(db)

    def create(self, **kwargs):
        if self.repo.get_by_cpf(kwargs.get("cpf", "")):
            raise ConflictException(f"CPF '{kwargs['cpf']}' já cadastrado.")
        return self.repo.create(**kwargs)

    def get_or_raise(self, client_id: int):
        client = self.repo.get_by_id(client_id)
        if not client:
            raise NotFoundException("Cliente", str(client_id))
        return client

    def list_all(self, skip: int = 0, limit: int = 50):
        return self.repo.list_all(skip=skip, limit=limit)

    def update(self, client_id: int, **kwargs):
        client = self.get_or_raise(client_id)
        return self.repo.update(client, **kwargs)

    def delete(self, client_id: int):
        client = self.get_or_raise(client_id)
        self.repo.delete(client)


# ─────────────────────────── Order Service ───────────────────────────

class OrderService:
    def __init__(self, db: Session):
        self.order_repo = OrderRepository(db)
        self.client_repo = ClientRepository(db)

    def create(self, client_id: int, description: str, total_value: float, status):
        client = self.client_repo.get_by_id(client_id)
        if not client:
            raise NotFoundException("Cliente", str(client_id))

        # RN01 — cliente inadimplente não pode ter mais de um pedido ativo
        if client.has_financial_pending:
            active_orders = self.order_repo.list_by_client(client_id)
            pending = [o for o in active_orders if o.status not in ("DELIVERED", "CANCELLED")]
            if pending:
                raise BusinessRuleException(
                    "RN01",
                    "Cliente possui pendência financeira em aberto. "
                    "Não é possível criar novo pedido enquanto houver pedidos ativos."
                )

        return self.order_repo.create(
            client_id=client_id, description=description,
            total_value=total_value, status=status
        )

    def get_or_raise(self, order_id: int):
        order = self.order_repo.get_by_id(order_id)
        if not order:
            raise NotFoundException("Pedido", str(order_id))
        return order

    def list_all(self, skip: int = 0, limit: int = 50):
        return self.order_repo.list_all(skip=skip, limit=limit)

    def list_by_client(self, client_id: int):
        client = self.client_repo.get_by_id(client_id)
        if not client:
            raise NotFoundException("Cliente", str(client_id))
        return self.order_repo.list_by_client(client_id)

    def update(self, order_id: int, **kwargs):
        order = self.get_or_raise(order_id)
        return self.order_repo.update(order, **kwargs)

    def delete(self, order_id: int):
        order = self.get_or_raise(order_id)
        self.order_repo.delete(order)


# ─────────────────────────── Chat Service ───────────────────────────

class ChatService:
    def __init__(self, db: Session):
        self.chat_repo = ChatRepository(db)
        self.client_repo = ClientRepository(db)
        self.order_repo = OrderRepository(db)
        self.ticket_repo = TicketRepository(db)

    def start_session(self) -> Tuple[object, str]:
        """RF01 — Inicia sessão e solicita identificação."""
        session = self.chat_repo.create_session()
        welcome = (
            "👋 Olá! Bem-vindo(a) ao ChatBot de Suporte.\n"
            "Para iniciar, informe seu *CPF* (formato: 000.000.000-00) "
            "ou o *número do seu pedido* (formato: ORD-000000)."
        )
        self.chat_repo.add_message(session.id, "bot", welcome)
        return session, welcome

    def identify_client(self, session_id: int, identifier: str) -> Tuple[object, str]:
        """RF01 + RN02 — Valida identificador; encerra sessão após 3 falhas."""
        session = self._get_active_session(session_id)
        self._check_timeout(session)

        import re
        client = None

        # Try CPF first
        cpf_clean = re.sub(r"\D", "", identifier)
        if len(cpf_clean) == 11:
            formatted_cpf = f"{cpf_clean[:3]}.{cpf_clean[3:6]}.{cpf_clean[6:9]}-{cpf_clean[9:]}"
            client = self.client_repo.get_by_cpf(formatted_cpf)

        # Try order number
        if not client and identifier.upper().startswith("ORD-"):
            order = self.order_repo.get_by_order_number(identifier.upper())
            if order:
                client = self.client_repo.get_by_id(order.client_id)

        if not client:
            attempts = session.identification_attempts + 1
            self.chat_repo.update_session(session, identification_attempts=attempts)

            # RN02 — max 3 attempts
            if attempts >= settings.MAX_IDENTIFICATION_ATTEMPTS:
                self.chat_repo.update_session(
                    session, status=SessionStatus.CLOSED, ended_at=_utcnow()
                )
                msg = (
                    "❌ Número máximo de tentativas atingido. "
                    "Sessão encerrada por segurança. Reinicie o atendimento."
                )
                self.chat_repo.add_message(session_id, "bot", msg)
                return session, msg

            remaining = settings.MAX_IDENTIFICATION_ATTEMPTS - attempts
            msg = (
                f"⚠️ Dados não encontrados. Tente novamente "
                f"({remaining} tentativa(s) restante(s))."
            )
            self.chat_repo.add_message(session_id, "bot", msg)
            return session, msg

        # Success
        masked = mask_cpf(client.cpf)  # RNF02
        self.chat_repo.update_session(session, client_id=client.id, identification_attempts=0)
        menu = (
            f"✅ Identificado(a): *{client.name}* (CPF: {masked})\n\n"
            "📋 Como posso te ajudar?\n"
            "1️⃣ Consultar status de pedido\n"
            "2️⃣ Dúvidas Frequentes (FAQ)\n"
            "3️⃣ Falar com atendente humano\n"
            "0️⃣ Encerrar atendimento"
        )
        self.chat_repo.add_message(session_id, "bot", menu)
        return session, menu

    def send_message(self, session_id: int, content: str, contact_reason=None) -> Tuple[object, str]:
        """RF02/RF03/RF04 — Processa mensagem do cliente."""
        session = self._get_active_session(session_id)
        self._check_timeout(session)

        self.chat_repo.add_message(session_id, "client", content)
        self.chat_repo.update_session(session, last_interaction_at=_utcnow())

        if contact_reason:
            self.chat_repo.update_session(session, contact_reason=contact_reason)

        choice = content.strip()
        response = self._process_choice(session, choice)
        self.chat_repo.add_message(session_id, "bot", response)
        return session, response

    def _process_choice(self, session, choice: str) -> str:
        if not session.client_id:
            return "Por favor, primeiro informe seu CPF ou número do pedido."

        client = self.client_repo.get_by_id(session.client_id)

        if choice == "1":
            # RF03 — Consulta de pedido
            self.chat_repo.update_session(session, contact_reason="ORDER_STATUS")
            if client.has_financial_pending:
                # RN01 — bloquear exibição de detalhes
                return (
                    "⚠️ Identificamos uma *pendência financeira* na sua conta.\n"
                    "Não é possível exibir detalhes do pedido até a regularização.\n"
                    "📞 Por favor, entre em contato com o setor financeiro."
                )
            orders = self.order_repo.list_by_client(client.id)
            if not orders:
                return "📦 Você não possui pedidos cadastrados."
            lines = ["📦 *Seus pedidos:*"]
            for o in orders:
                lines.append(f"• {o.order_number} — {o.status.value} (R$ {o.total_value:.2f})")
            return "\n".join(lines)

        elif choice == "2":
            self.chat_repo.update_session(session, contact_reason="FAQ")
            return (
                "❓ *Dúvidas Frequentes:*\n"
                "1. Prazo de entrega: 5 a 10 dias úteis.\n"
                "2. Cancelamento: possível em até 7 dias após a compra.\n"
                "3. Troca/Devolução: entre em contato com suporte.\n"
                "4. Pagamento: aceitamos cartão, boleto e Pix.\n\n"
                "Seu problema foi resolvido? (S/N)"
            )

        elif choice.upper() == "S":
            self.chat_repo.update_session(session, status=SessionStatus.CLOSED, ended_at=_utcnow())
            return (
                "✅ Ótimo! Ficamos felizes em ajudar.\n"
                "Por favor, avalie seu atendimento de 1 a 5 ⭐\n"
                "(Use o endpoint /chat/rate para registrar sua nota)"
            )

        elif choice.upper() == "N" or choice == "3":
            # RF04 — Transbordo (RN03)
            now = _utcnow()
            is_business_hours = (
                now.weekday() < 5 and
                settings.HUMAN_SUPPORT_START_HOUR <= now.hour < settings.HUMAN_SUPPORT_END_HOUR
            )
            if is_business_hours:
                self.chat_repo.update_session(session, status=SessionStatus.TRANSFERRED)
                return (
                    "👤 Transferindo para um atendente humano...\n"
                    "Tempo médio de espera: 5 minutos. Aguarde!"
                )
            else:
                # RN04 — fora do horário: gerar ticket
                self.ticket_repo.create(
                    session_id=session.id,
                    client_id=session.client_id,
                    subject="Solicitação de atendimento humano fora do horário",
                    description="Cliente solicitou falar com atendente fora do horário comercial.",
                )
                self.chat_repo.update_session(session, status=SessionStatus.CLOSED, ended_at=_utcnow())
                return (
                    "🕐 Atendimento humano disponível de *segunda a sexta, das 08h às 18h*.\n"
                    "📋 Seu chamado foi registrado e nossa equipe retornará em breve!"
                )

        elif choice == "0":
            self.chat_repo.update_session(session, status=SessionStatus.CLOSED, ended_at=_utcnow())
            return "👋 Atendimento encerrado. Obrigado pelo contato!"

        return (
            "❓ Opção inválida. Escolha:\n"
            "1 - Consultar pedido | 2 - FAQ | 3 - Falar com humano | 0 - Sair"
        )

    def rate_session(self, session_id: int, score: float) -> str:
        session = self.chat_repo.get_session(session_id)
        if not session:
            raise NotFoundException("Sessão", str(session_id))
        self.chat_repo.update_session(session, satisfaction_score=score)
        return f"Avaliação de {score:.1f}⭐ registrada. Obrigado!"

    def get_messages(self, session_id: int):
        return self.chat_repo.get_messages(session_id)

    def get_metrics(self):
        return self.chat_repo.get_weekly_metrics()

    def _get_active_session(self, session_id: int):
        session = self.chat_repo.get_session(session_id)
        if not session:
            raise NotFoundException("Sessão", str(session_id))
        if session.status != SessionStatus.ACTIVE:
            raise BusinessRuleException("SESSION", "Esta sessão já foi encerrada.")
        return session

    def _check_timeout(self, session):
        """RN05 — Encerra sessão após 5 minutos de inatividade."""
        if session.last_interaction_at:
            elapsed = _utcnow() - session.last_interaction_at.replace(tzinfo=timezone.utc)
            if elapsed > timedelta(minutes=settings.SESSION_TIMEOUT_MINUTES):
                self.chat_repo.update_session(
                    session, status=SessionStatus.TIMEOUT, ended_at=_utcnow()
                )
                raise SessionExpiredException()


# ─────────────────────────── Ticket Service ───────────────────────────

class TicketService:
    def __init__(self, db: Session):
        self.repo = TicketRepository(db)

    def create(self, **kwargs):
        return self.repo.create(**kwargs)

    def get_or_raise(self, ticket_id: int):
        t = self.repo.get_by_id(ticket_id)
        if not t:
            raise NotFoundException("Ticket", str(ticket_id))
        return t

    def list_all(self, skip: int = 0, limit: int = 50):
        return self.repo.list_all(skip=skip, limit=limit)

    def update(self, ticket_id: int, **kwargs):
        ticket = self.get_or_raise(ticket_id)
        if kwargs.get("status") == TicketStatus.RESOLVED:
            kwargs["resolved_at"] = _utcnow()
        return self.repo.update(ticket, **kwargs)

    def delete(self, ticket_id: int):
        ticket = self.get_or_raise(ticket_id)
        self.repo.delete(ticket)


# ─────────────────────────── FAQ Service ───────────────────────────

class FAQService:
    def __init__(self, db: Session):
        self.repo = FAQRepository(db)

    def create(self, **kwargs):
        return self.repo.create(**kwargs)

    def get_or_raise(self, faq_id: int):
        faq = self.repo.get_by_id(faq_id)
        if not faq:
            raise NotFoundException("FAQ", str(faq_id))
        return faq

    def list_all(self, skip: int = 0, limit: int = 50, only_active: bool = False):
        if only_active:
            return self.repo.list_active()
        return self.repo.list_all(skip=skip, limit=limit)

    def update(self, faq_id: int, **kwargs):
        faq = self.get_or_raise(faq_id)
        return self.repo.update(faq, **kwargs)

    def delete(self, faq_id: int):
        faq = self.get_or_raise(faq_id)
        self.repo.delete(faq)