from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints.clients import router as clients_router
from app.api.v1.endpoints.orders import router as orders_router
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.tickets_faqs import tickets_router, faq_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(clients_router)
api_router.include_router(orders_router)
api_router.include_router(chat_router)
api_router.include_router(tickets_router)
api_router.include_router(faq_router)