import secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from auth.security import hash_password, verify_password
from database.models import VerificationCode


class VerificationService:
    def __init__(self, db: Session):
        self.db = db

    def generate_code(self) -> str:
        return f"{secrets.randbelow(1_000_000):06d}"

    def hash_code(self, code: str) -> str:
        return hash_password(code)

    def verify_code(self, code: str, hashed_code: str) -> bool:
        return verify_password(code, hashed_code)

    def create_code(self, user_id: str, purpose: str):
        stmt = select(VerificationCode).where(
            VerificationCode.user_id == user_id,
            VerificationCode.purpose == purpose,
        )

        existing_codes = self.db.execute(stmt).scalars().all()

        for existing_code in existing_codes:
            self.db.delete(existing_code)

        code = self.generate_code()
        hashed_code = self.hash_code(code)

        verification_code = VerificationCode(
            user_id=user_id,
            hashed_code=hashed_code,
            purpose=purpose,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            failed_attempts=0,
        )

        self.db.add(verification_code)
        self.db.commit()
        self.db.refresh(verification_code)

        return code

    def validate_code(self, user_id: str, purpose: str, code: str):
        stmt = select(VerificationCode).where(
            VerificationCode.user_id == user_id,
            VerificationCode.purpose == purpose,
        )

        verification_code = self.db.execute(stmt).scalar_one_or_none()

        if verification_code is None:
            return "invalid_code"

        now = datetime.now(timezone.utc)

        if verification_code.expires_at <= now:
            self.db.delete(verification_code)
            self.db.commit()
            return "expired_code"

        if verification_code.failed_attempts >= 5:
            self.db.delete(verification_code)
            self.db.commit()
            return "too_many_attempts"

        if not self.verify_code(code, verification_code.hashed_code):
            verification_code.failed_attempts += 1
            self.db.commit()

            if verification_code.failed_attempts >= 5:
                self.db.delete(verification_code)
                self.db.commit()
                return "too_many_attempts"

            return "invalid_code"

        self.db.delete(verification_code)
        self.db.commit()

        return "valid"

    def can_resend_code(
            self,
            user_id: str,
            purpose: str,
            cooldown_seconds: int = 60,
    ) -> bool:
        stmt = select(VerificationCode).where(
            VerificationCode.user_id == user_id,
            VerificationCode.purpose == purpose,
        )

        verification_code = self.db.execute(stmt).scalar_one_or_none()

        if verification_code is None:
            return True

        now = datetime.now(timezone.utc)
        elapsed = (now - verification_code.created_at).total_seconds()

        return elapsed >= cooldown_seconds
