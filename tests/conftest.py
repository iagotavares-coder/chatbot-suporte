import pytest
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base, get_db
from app.core.security import get_password_hash
from app.models.models import User, Client, Order, FAQ, UserRole, OrderStatus

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def safe_hash(password: str) -> str:
    return get_password_hash(password.encode("utf-8")[:72].decode("utf-8", errors="ignore"))


def build_test_app(test_db_session):
    from app.api.v1.router import api_router
    from app.core.exceptions import AppException
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
    from starlette.requests import Request

    @asynccontextmanager
    async def test_lifespan(application: FastAPI):
        yield

    test_app = FastAPI(lifespan=test_lifespan)
    test_app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    @test_app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})

    @test_app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"error": {"code": "INTERNAL_ERROR", "message": str(exc)}})

    def override_get_db():
        try:
            yield test_db_session
        finally:
            pass

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.include_router(api_router)
    return test_app


@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    test_app = build_test_app(db)
    with TestClient(test_app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def admin_user(db):
    user = User(
        name="Admin Teste",
        email="admin@test.com",
        hashed_password=safe_hash("admin123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def support_user(db):
    user = User(
        name="Suporte Teste",
        email="suporte@test.com",
        hashed_password=safe_hash("suporte123"),
        role=UserRole.SUPPORT,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_token(client, admin_user):
    resp = client.post("/api/v1/auth/login", json={"email": "admin@test.com", "password": "admin123"})
    return resp.json()["access_token"]


@pytest.fixture
def support_token(client, support_user):
    resp = client.post("/api/v1/auth/login", json={"email": "suporte@test.com", "password": "suporte123"})
    return resp.json()["access_token"]


@pytest.fixture
def sample_client(db):
    c = Client(
        name="João Teste",
        cpf="123.456.789-00",
        email="joao@test.com",
        has_financial_pending=False,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture
def client_with_debt(db):
    c = Client(
        name="Maria Devedora",
        cpf="999.888.777-66",
        email="maria@test.com",
        has_financial_pending=True,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture
def sample_order(db, sample_client):
    o = Order(
        order_number="ORD-TEST01",
        client_id=sample_client.id,
        status=OrderStatus.SHIPPED,
        description="Produto Teste",
        total_value=100.00,
    )
    db.add(o)
    db.commit()
    db.refresh(o)
    return o