from fastapi import FastAPI
from services.chat_service import ChatService
from api.routes import conversations

app = FastAPI(
    title="OLYRN API",
    description="Local AI Assistant API",
    version="1.0.0",
)

app.include_router(conversations.router)

chat_service = ChatService()

@app.get("/health")
def health_check():
    return {"status": "healthy"}