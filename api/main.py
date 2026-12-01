from fastapi import FastAPI
from api.routes import conversations

app = FastAPI(
    title="OLYRN API",
    description="Local AI Assistant API",
    version="1.0.0",
)

app.include_router(conversations.router)

@app.get("/health")
def health_check():
    return {"status": "healthy"}