import pytest
import jwt
from datetime import timedelta
from auth.tokens import create_access_token, decode_access_token


def test_create_access_token():
    token = create_access_token({"sub": "user-123"})

    payload = decode_access_token(token)

    assert payload["sub"] == "user-123"
    assert "exp" in payload


def test_create_access_token_with_custom_expiration():
    token = create_access_token(
        {"sub": "user-123"},
        expires_delta=timedelta(minutes=5),
    )

    payload = decode_access_token(token)

    assert payload["sub"] == "user-123"
    assert "exp" in payload


def test_decode_expired_token():
    token = create_access_token(
        {"sub": "user-123"},
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_decode_invalid_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid.token.value")



def test_create_access_token_without_secret_key(monkeypatch):
    monkeypatch.setattr("auth.tokens.SECRET_KEY", None)

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_access_token({"sub": "user-123"})


def test_decode_access_token_without_secret_key(monkeypatch):
    monkeypatch.setattr("auth.tokens.SECRET_KEY", None)

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        decode_access_token("some.token.value")


def test_create_access_token_with_weak_secret_key(monkeypatch):
    monkeypatch.setattr("auth.tokens.SECRET_KEY", "short")

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_access_token({"sub": "user-123"})



def test_create_access_token_does_not_modify_original_data():
    data = {"sub": "user-123"}
    original_data = data.copy()

    create_access_token(data)

    assert data == original_data


def test_create_access_token_with_zero_expiration():
    with pytest.raises(jwt.ExpiredSignatureError):
        token = create_access_token(
            {"sub": "user-123"},
            expires_delta=timedelta(seconds=0),
        )
        decode_access_token(token)


def test_decode_token_with_invalid_signature():
    token = create_access_token({"sub": "user-123"})

    invalid_token = token[:-1] + (
        "a" if token[-1] != "a" else "b"
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(invalid_token)
