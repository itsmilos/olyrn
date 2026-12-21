from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies import get_db, get_current_user
from api.schemas import (
    UserCreate,
    UserResponse,
    UserLogin,
    TokenResponse,
    VerifyEmailRequest,
    ResendVerificationRequest
)
from services.user_service import UserService
from auth.tokens import create_access_token
from services.verification_service import VerificationService
from services.email_service import EmailService

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

@router.post("/register", response_model=UserResponse, status_code=201)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    user_service = UserService(db)

    user = user_service.create_user(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password,
    )

    if isinstance(user, dict):
        raise HTTPException(status_code=409, detail=user["error"])

    verification_service = VerificationService(db)
    email_service = EmailService()

    try:
        code = verification_service.create_code(
            user_id=user.id,
            purpose="registration",
        )

        email_service.send_verification_email(
            to_email=user.email,
            code=code,
        )

    except Exception:
        db.rollback()
        db.delete(user)
        db.commit()

        raise HTTPException(
            status_code=503,
            detail="Unable to send verification email. Please try again.",
        )

    return user


@router.post("/login", response_model=TokenResponse)
def login(user_data: UserLogin, db: Session = Depends(get_db)):
    db_user = UserService(db)
    user = db_user.authenticate_user(user_data.email, user_data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    if not user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in.",
        )

    user_token = create_access_token({"sub": user.id})

    return {"access_token": user_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user = Depends(get_current_user)):
    return current_user


@router.post("/verify-email", response_model=UserResponse)
def verify_email(
    verification_data: VerifyEmailRequest,
    db: Session = Depends(get_db),
):
    user_service = UserService(db)
    user = user_service.get_user_by_email(verification_data.email)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Invalid verification request.",
        )

    if user.is_verified:
        raise HTTPException(
            status_code=409,
            detail="Email is already verified.",
        )

    verification_service = VerificationService(db)

    result = verification_service.validate_code(
        user_id=user.id,
        purpose="registration",
        code=verification_data.code,
    )

    if result != "valid":
        errors = {
            "invalid_code": (400, "Invalid verification code."),
            "expired_code": (400, "Verification code has expired."),
            "too_many_attempts": (429, "Too many failed attempts. Request a new code."),
        }

        status_code, detail = errors.get(
            result,
            (400, "Verification failed."),
        )

        raise HTTPException(status_code=status_code, detail=detail)

    return user_service.verify_user_email(user)


@router.post("/resend-verification")
def resend_verification(
    verification_data: ResendVerificationRequest,
    db: Session = Depends(get_db),
):
    user_service = UserService(db)
    user = user_service.get_user_by_email(verification_data.email)

    if user is None or user.is_verified:
        return {
            "message": "If the account requires verification, a new code will be sent."
        }

    verification_service = VerificationService(db)

    if not verification_service.can_resend_code(
            user_id=user.id,
            purpose="registration",
    ):
        raise HTTPException(
            status_code=429,
            detail="Please wait before requesting another verification code.",
        )

    email_service = EmailService()

    try:
        code = verification_service.create_code(
            user_id=user.id,
            purpose="registration",
        )

        email_service.send_verification_email(
            to_email=user.email,
            code=code,
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Unable to send verification email. Please try again.",
        )

    return {
        "message": "If the account requires verification, a new code will be sent."
    }
