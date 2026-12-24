import pytest
import jwt
from types import SimpleNamespace
from unittest.mock import MagicMock
from fastapi import HTTPException
from api.dependencies import (
    get_db,
    get_chat_service,
    get_conversation_service,
    get_current_user
)


def test_get_current_user_success(monkeypatch):
    user = SimpleNamespace(id="user-123")
    db = MagicMock()

    monkeypatch.setattr(
        "api.dependencies.decode_access_token",
        lambda token: {"sub": "user-123"},
    )

    monkeypatch.setattr(
        "api.dependencies.UserService.get_user_by_id",
        lambda self, user_id: user,
    )

    result = get_current_user(token="valid-token", db=db)

    assert result is user


def test_get_current_user_invalid_token(monkeypatch):
    db = MagicMock()

    monkeypatch.setattr(
        "api.dependencies.decode_access_token",
        MagicMock(side_effect=jwt.InvalidTokenError),
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token="invalid-token", db=db)

    assert exc.value.status_code == 401
    assert exc.value.headers == {"WWW-Authenticate": "Bearer"}


def test_get_current_user_missing_sub(monkeypatch):
    db = MagicMock()

    monkeypatch.setattr(
        "api.dependencies.decode_access_token",
        lambda token: {},
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token="valid-token", db=db)

    assert exc.value.status_code == 401


@pytest.mark.parametrize("user_id", ["", None, 123, [], {}])
def test_get_current_user_invalid_sub(monkeypatch, user_id):
    db = MagicMock()

    monkeypatch.setattr(
        "api.dependencies.decode_access_token",
        lambda token: {"sub": user_id},
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token="valid-token", db=db)

    assert exc.value.status_code == 401


def test_get_current_user_nonexistent_user(monkeypatch):
    db = MagicMock()

    monkeypatch.setattr(
        "api.dependencies.decode_access_token",
        lambda token: {"sub": "unknown-user"},
    )

    monkeypatch.setattr(
        "api.dependencies.UserService.get_user_by_id",
        lambda self, user_id: None,
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token="valid-token", db=db)

    assert exc.value.status_code == 401


def test_get_current_user_secret_key_configuration_error(monkeypatch):
    db = MagicMock()

    monkeypatch.setattr(
        "api.dependencies.decode_access_token",
        MagicMock(side_effect=RuntimeError("SECRET_KEY is missing")),
    )

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        get_current_user(token="valid-token", db=db)


def test_get_db_closes_session(monkeypatch):
    mock_db = MagicMock()

    monkeypatch.setattr(
        "api.dependencies.SessionLocal",
        lambda: mock_db,
    )

    generator = get_db()

    db = next(generator)

    assert db is mock_db

    with pytest.raises(StopIteration):
        next(generator)

    mock_db.close.assert_called_once()


def test_get_chat_service():
    from services.chat_service import ChatService

    service = get_chat_service()

    assert isinstance(service, ChatService)


def test_get_conversation_service(monkeypatch):
    from services.conversation_service import ConversationService

    mock_db = MagicMock()

    service = get_conversation_service(db=mock_db)

    assert isinstance(service, ConversationService)
    assert service.db is mock_db