from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies import get_db, get_current_user
from api.schemas import UserCreate, UserResponse, UserLogin, TokenResponse
from services.user_service import UserService
from auth.tokens import create_access_token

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

@router.post("/login", response_model=TokenResponse)
def login(user_data: UserLogin, db: Session = Depends(get_db)):
    db_user = UserService(db)
    user = db_user.authenticate_user(user_data.email, user_data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    user_token = create_access_token({"sub": user.id})

    return {"access_token": user_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user = Depends(get_current_user)):
    return current_user