from services.chat_service import ChatService
from database.connection import SessionLocal

chat_service = ChatService()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()