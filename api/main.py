from fastapi import FastAPI
from api.routes import conversations
from api.routes.auth import router

app = FastAPI(
    title="OLYRN API",
    description="Local AI Assistant API",
    version="1.0.0",
)

app.include_router(conversations.router)
app.include_router(router)

@app.get("/health")
def health_check():
    return {"status": "healthy"}