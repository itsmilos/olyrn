from sqlalchemy.orm import Session
from sqlalchemy import select
from database.models import User
from auth.security import hash_password, verify_password


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def get_user_by_email(self, email: str):
        stmt = select(User).where(User.email == email)
        result = self.db.execute(stmt)
        return result.scalar_one_or_none()

    def get_user_by_username(self, username: str):
        stmt = select(User).where(User.username == username)
        result = self.db.execute(stmt)
        return result.scalar_one_or_none()

    def create_user(self, username: str, email: str, password: str):
        existing_user = self.get_user_by_email(email)
        if existing_user:
            return {"error": "User with this email already exists!"}
        existing_username = self.get_user_by_username(username)
        if existing_username:
            return {"error": "User with this username already exists!"}

        user = User(username=username, email=email, hashed_password=hash_password(password), is_verified=False)
        self.db.add(user)
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        self.db.refresh(user)
        return user

    def authenticate_user(self, email: str, password: str):
        user = self.get_user_by_email(email)

        if user:
            is_valid = verify_password(password, user.hashed_password)

            if not is_valid:
                return None

            return user

        return None

    def get_user_by_id(self, user_id: int):
        stmt = select(User).where(User.id == user_id)
        result = self.db.execute(stmt)
        return result.scalar_one_or_none()

    def verify_user_email(self, user: User):
        user.is_verified = True
        self.db.commit()
        self.db.refresh(user)

        return user