from fastapi import FastAPI
from api.routes import conversations
from api.routes.auth import router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="OLYRN API",
    description="Local AI Assistant API",
    version="1.0.0",
)

app.include_router(conversations.router)
app.include_router(router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "healthy"}