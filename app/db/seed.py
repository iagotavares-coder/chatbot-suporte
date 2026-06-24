"""Seed initial data for development and testing."""
from sqlalchemy.orm import Session
from app.core.security import get_password_hash
from app.models.models import User, Client, Order, FAQ, UserRole, OrderStatus


def seed_database(db: Session) -> None:
    """Populate the database with initial sample data."""

    # Skip if already seeded
    if db.query(User).filter(User.email == "admin@chatbot.com").first():
        return

    # ── Admin user ──
    admin = User(
        name="Administrador",
        email="admin@chatbot.com",
        hashed_password=get_password_hash("admin123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    support = User(
        name="Atendente Suporte",
        email="suporte@chatbot.com",
        hashed_password=get_password_hash("suporte123"),
        role=UserRole.SUPPORT,
        is_active=True,
    )
    db.add_all([admin, support])
    db.flush()

    # ── Clients ──
    client1 = Client(
        name="João da Silva",
        cpf="123.456.789-00",
        email="joao@email.com",
        phone="(61) 99999-0000",
        has_financial_pending=False,
    )
    client2 = Client(
        name="Maria Oliveira",
        cpf="987.654.321-00",
        email="maria@email.com",
        phone="(61) 88888-0000",
        has_financial_pending=True,  # Client with financial pending (RN01)
    )
    client3 = Client(
        name="Carlos Mendes",
        cpf="111.222.333-44",
        email="carlos@email.com",
        phone="(61) 77777-0000",
        has_financial_pending=False,
    )
    db.add_all([client1, client2, client3])
    db.flush()

    # ── Orders ──
    orders = [
        Order(order_number="ORD-000001", client_id=client1.id, status=OrderStatus.SHIPPED,
              description="Notebook Dell Inspiron 15", total_value=3500.00),
        Order(order_number="ORD-000002", client_id=client1.id, status=OrderStatus.DELIVERED,
              description="Mouse Logitech MX Master", total_value=450.00),
        Order(order_number="ORD-000003", client_id=client2.id, status=OrderStatus.PENDING,
              description="Teclado Mecânico Keychron K2", total_value=680.00),
        Order(order_number="ORD-000004", client_id=client3.id, status=OrderStatus.PROCESSING,
              description="Monitor LG 27 polegadas", total_value=1800.00),
    ]
    db.add_all(orders)

    # ── FAQs ──
    faqs = [
        FAQ(question="Qual o prazo de entrega?",
            answer="O prazo de entrega é de 5 a 10 dias úteis após a confirmação do pagamento.",
            category="Entrega", is_active=True, created_by_id=admin.id),
        FAQ(question="Como cancelar um pedido?",
            answer="O cancelamento pode ser feito em até 7 dias após a compra, acessando 'Meus Pedidos'.",
            category="Cancelamento", is_active=True, created_by_id=admin.id),
        FAQ(question="Quais formas de pagamento são aceitas?",
            answer="Aceitamos cartão de crédito, boleto bancário e Pix.",
            category="Pagamento", is_active=True, created_by_id=admin.id),
        FAQ(question="Como rastrear meu pedido?",
            answer="Informe seu CPF ou número do pedido no chatbot para consultar o status atualizado.",
            category="Entrega", is_active=True, created_by_id=admin.id),
        FAQ(question="Como solicitar troca ou devolução?",
            answer="Entre em contato com nosso suporte em até 30 dias após o recebimento.",
            category="Troca", is_active=True, created_by_id=admin.id),
    ]
    db.add_all(faqs)
    db.commit()

    print("✅ Banco de dados populado com dados iniciais.")