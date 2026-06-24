"""
Automated test suite — ChatBot Suporte API
Covering: Auth, Clients, Orders, Chat flow, Business Rules (RN01–RN05)
"""
import pytest


# ═══════════════════════════════════════════
# TC01 — Auth: Login com credenciais válidas
# ═══════════════════════════════════════════

class TestAuthentication:
    def test_login_success(self, client, admin_user):
        """TC01 — Login com e-mail e senha corretos retorna JWT."""
        resp = client.post("/api/v1/auth/login", json={
            "email": "admin@test.com", "password": "admin123"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client, admin_user):
        """TC02 — Login com senha errada retorna 401."""
        resp = client.post("/api/v1/auth/login", json={
            "email": "admin@test.com", "password": "senhaerrada"
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        """TC03 — Login com e-mail inexistente retorna 401."""
        resp = client.post("/api/v1/auth/login", json={
            "email": "naoexiste@test.com", "password": "qualquer"
        })
        assert resp.status_code == 401

    def test_protected_route_without_token(self, client):
        """TC04 — Rota protegida sem token retorna 403."""
        resp = client.get("/api/v1/users/")
        assert resp.status_code in (401, 403)

    def test_get_me(self, client, admin_token):
        """TC05 — /users/me retorna perfil do usuário autenticado."""
        resp = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "admin@test.com"


# ═══════════════════════════════════════════
# TC06 — Clients CRUD
# ═══════════════════════════════════════════

class TestClients:
    def test_create_client(self, client, admin_token):
        """TC06 — Criação de cliente com CPF válido."""
        resp = client.post("/api/v1/clients/", json={
            "name": "Teste Cliente",
            "cpf": "111.222.333-44",
            "email": "teste@test.com",
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 201
        assert resp.json()["cpf"] == "111.222.333-44"

    def test_create_client_duplicate_cpf(self, client, admin_token, sample_client):
        """TC07 — CPF duplicado retorna 409 Conflict."""
        resp = client.post("/api/v1/clients/", json={
            "name": "Outro Cliente",
            "cpf": "123.456.789-00",  # same as sample_client
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 409

    def test_list_clients(self, client, admin_token, sample_client):
        """TC08 — Listagem de clientes retorna lista não vazia."""
        resp = client.get("/api/v1/clients/", headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_get_client_by_id(self, client, admin_token, sample_client):
        """TC09 — Busca por ID retorna cliente correto."""
        resp = client.get(f"/api/v1/clients/{sample_client.id}",
                          headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert resp.json()["id"] == sample_client.id

    def test_get_client_not_found(self, client, admin_token):
        """TC10 — Busca por ID inexistente retorna 404."""
        resp = client.get("/api/v1/clients/99999",
                          headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 404

    def test_update_client(self, client, admin_token, sample_client):
        """TC11 — Atualização de cliente altera campo corretamente."""
        resp = client.patch(f"/api/v1/clients/{sample_client.id}",
                            json={"name": "João Atualizado"},
                            headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "João Atualizado"

    def test_delete_client(self, client, admin_token, sample_client):
        """TC12 — Exclusão de cliente retorna 200."""
        resp = client.delete(f"/api/v1/clients/{sample_client.id}",
                             headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200


# ═══════════════════════════════════════════
# TC13 — Orders CRUD + RN01
# ═══════════════════════════════════════════

class TestOrders:
    def test_create_order(self, client, admin_token, sample_client):
        """TC13 — Criação de pedido para cliente adimplente."""
        resp = client.post("/api/v1/orders/", json={
            "client_id": sample_client.id,
            "description": "Produto de Teste",
            "total_value": 299.99,
            "status": "PENDING"
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 201
        assert "order_number" in resp.json()

    def test_rn01_financial_block(self, client, admin_token, client_with_debt, db):
        """TC14 — RN01: cliente inadimplente com pedido ativo não pode criar novo pedido."""
        from app.models.models import Order, OrderStatus
        existing = Order(
            order_number="ORD-DEBT01",
            client_id=client_with_debt.id,
            status=OrderStatus.PENDING,
            total_value=500.0,
        )
        db.add(existing)
        db.commit()

        resp = client.post("/api/v1/orders/", json={
            "client_id": client_with_debt.id,
            "description": "Tentativa bloqueada",
            "total_value": 100.0,
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 422
        assert "RN01" in str(resp.json())

    def test_update_order_status(self, client, admin_token, sample_order):
        """TC15 — Atualização de status do pedido."""
        resp = client.patch(f"/api/v1/orders/{sample_order.id}",
                            json={"status": "DELIVERED"},
                            headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "DELIVERED"

    def test_list_orders_by_client(self, client, admin_token, sample_client, sample_order):
        """TC16 — Listagem de pedidos por cliente."""
        resp = client.get(f"/api/v1/orders/client/{sample_client.id}",
                          headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert len(resp.json()) >= 1


# ═══════════════════════════════════════════
# TC17 — Chat Flow + Business Rules
# ═══════════════════════════════════════════

class TestChatFlow:
    def test_start_session(self, client):
        """TC17 — Início de sessão retorna session_id e mensagem de boas-vindas."""
        resp = client.post("/api/v1/chat/start")
        assert resp.status_code == 200
        data = resp.json()
        assert "session_id" in data
        assert "message" in data

    def test_identify_client_by_cpf(self, client, sample_client):
        """TC18 — Identificação por CPF válido retorna menu principal."""
        start = client.post("/api/v1/chat/start").json()
        resp = client.post(
            f"/api/v1/chat/identify?session_id={start['session_id']}",
            json={"identifier": "123.456.789-00"}
        )
        assert resp.status_code == 200
        assert "menu" in resp.json()["message"].lower() or "ajudar" in resp.json()["message"].lower()

    def test_rn02_max_identification_attempts(self, client):
        """TC19 — RN02: após 3 tentativas inválidas a sessão é encerrada."""
        start = client.post("/api/v1/chat/start").json()
        sid = start["session_id"]

        for _ in range(3):
            resp = client.post(
                f"/api/v1/chat/identify?session_id={sid}",
                json={"identifier": "000.000.000-00"}
            )

        assert resp.status_code == 200
        assert "encerrada" in resp.json()["message"].lower() or "máximo" in resp.json()["message"].lower()

    def test_consult_order_with_financial_pending(self, client, client_with_debt):
        """TC20 — RN01: consulta de pedido para cliente inadimplente exibe aviso financeiro."""
        start = client.post("/api/v1/chat/start").json()
        sid = start["session_id"]

        client.post(
            f"/api/v1/chat/identify?session_id={sid}",
            json={"identifier": "999.888.777-66"}
        )

        resp = client.post("/api/v1/chat/message", json={
            "session_id": sid,
            "content": "1",
        })
        assert resp.status_code == 200
        msg = resp.json()["message"].lower()
        assert "pendência" in msg or "financeiro" in msg

    def test_rate_session(self, client):
        """TC21 — Avaliação de atendimento registra nota com sucesso."""
        start = client.post("/api/v1/chat/start").json()
        resp = client.post("/api/v1/chat/rate", json={
            "session_id": start["session_id"],
            "score": 4.5
        })
        assert resp.status_code == 200
        assert "4.5" in resp.json()["message"] or "avalia" in resp.json()["message"].lower()


# ═══════════════════════════════════════════
# TC22 — FAQ CRUD
# ═══════════════════════════════════════════

class TestFAQ:
    def test_create_and_list_faq(self, client, admin_token):
        """TC22 — Criação e listagem de FAQ."""
        client.post("/api/v1/faqs/", json={
            "question": "Como rastrear pedido?",
            "answer": "Informe o número do pedido no chat.",
            "category": "Entrega"
        }, headers={"Authorization": f"Bearer {admin_token}"})

        resp = client.get("/api/v1/faqs/")
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_update_faq(self, client, admin_token, db):
        """TC23 — Atualização de FAQ altera resposta."""
        from app.models.models import FAQ
        faq = FAQ(question="P?", answer="R.", is_active=True)
        db.add(faq)
        db.commit()
        db.refresh(faq)

        resp = client.patch(f"/api/v1/faqs/{faq.id}",
                            json={"answer": "Nova resposta."},
                            headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert resp.json()["answer"] == "Nova resposta."


# ═══════════════════════════════════════════
# TC24 — Security
# ═══════════════════════════════════════════

class TestSecurity:
    def test_cpf_masking(self):
        """TC24 — Mascaramento de CPF (RNF02)."""
        from app.core.security import mask_cpf
        masked = mask_cpf("123.456.789-00")
        assert masked == "***.456.***-00"
        assert "123" not in masked

    def test_support_cannot_delete_user(self, client, support_token, admin_user):
        """TC25 — Atendente sem perfil ADMIN não pode excluir usuário (403)."""
        resp = client.delete(f"/api/v1/users/{admin_user.id}",
                             headers={"Authorization": f"Bearer {support_token}"})
        assert resp.status_code == 403