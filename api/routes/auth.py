from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies import get_db
from api.schemas import UserCreate, UserResponse
from services.user_service import UserService

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)
@router.post("/register", response_model=UserResponse, status_code=201)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    db_user = UserService(db)
    user = db_user.create_user(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password
    )

    if isinstance(user, dict):
        raise HTTPException(status_code=409, detail=user["error"])

    return user