from services.chat_service import ChatService
from database.connection import SessionLocal
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
import jwt
from auth.tokens import decode_access_token
from services.user_service import UserService
from sqlalchemy.orm import Session
from services.conversation_service import ConversationService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_conversation_service(db: Session = Depends(get_db)):
    return ConversationService(db)

def get_chat_service():
    return ChatService()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")

        if not isinstance(user_id, str) or not user_id:
            raise credentials_exception

    except jwt.InvalidTokenError:
        raise credentials_exception

    user = UserService(db).get_user_by_id(user_id)

    if user is None:
        raise credentials_exception

    return user