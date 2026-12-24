
import os
import jwt

from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def _get_secret_key() -> str:
    if not isinstance(SECRET_KEY, str) or len(SECRET_KEY.encode("utf-8")) < 32:
        raise RuntimeError(
            "SECRET_KEY must be configured and contain at least 32 bytes"
        )

    return SECRET_KEY


def create_access_token(
    data: dict,
    expires_delta: timedelta | None = None,
):
    secret_key = _get_secret_key()

    to_encode = data.copy()

    expiration = (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    expire = datetime.now(timezone.utc) + expiration

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        secret_key,
        algorithm=ALGORITHM,
    )

    return encoded_jwt


def decode_access_token(token: str):
    secret_key = _get_secret_key()

    return jwt.decode(
        token,
        secret_key,
        algorithms=[ALGORITHM],
    )
