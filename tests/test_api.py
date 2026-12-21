from types import SimpleNamespace
from unittest.mock import MagicMock
from api.dependencies import get_db
from database.models import User
import pytest
from fastapi.testclient import TestClient
from api.main import app
from api.dependencies import (
    get_conversation_service,
    get_chat_service,
    get_current_user,
)
from datetime import datetime, timezone

client = TestClient(app)


@pytest.fixture
def mock_services():
    conversation_service = MagicMock()
    chat_service = MagicMock()

    current_user = SimpleNamespace(id="test-user-id")

    app.dependency_overrides[get_conversation_service] = (
        lambda: conversation_service
    )
    app.dependency_overrides[get_chat_service] = (
        lambda: chat_service
    )
    app.dependency_overrides[get_current_user] = (
        lambda: current_user
    )

    yield {
        "conversation": conversation_service,
        "chat": chat_service,
    }

    app.dependency_overrides.clear()

@pytest.fixture
def mock_db():
    db = MagicMock()

    app.dependency_overrides[get_db] = lambda: db

    yield db

    app.dependency_overrides.clear()

def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_create_conversation(mock_services):
    conversation = SimpleNamespace(
        id="test-id",
        created_at="2026-12-07T12:00:00",
        updated_at="2026-12-07T12:00:00",
        model="qwen3:4b",
        mode="/default",
        messages=[],
    )

    mock_services["conversation"].create_conversation.return_value = conversation

    response = client.post("/conversations/")

    assert response.status_code == 201
    assert response.json()["id"] == "test-id"

    mock_services["conversation"].create_conversation.assert_called_once_with(
        user_id="test-user-id",
        model="qwen3:4b",
        mode="/default",
    )


def test_list_conversations(mock_services):
    mock_services["conversation"].get_user_conversations.return_value = []

    response = client.get("/conversations/")

    assert response.status_code == 200
    assert response.json() == []

    mock_services["conversation"].get_user_conversations.assert_called_once_with(
        user_id="test-user-id"
    )


def test_get_conversation(mock_services):
    conversation = SimpleNamespace(
        id="test-id",
        created_at="2026-12-07T12:00:00",
        updated_at="2026-12-07T12:00:00",
        model="qwen3:4b",
        mode="/default",
        messages=[],
    )

    mock_services["conversation"].get_conversation.return_value = conversation
    mock_services["conversation"].get_conversation_messages.return_value = []

    response = client.get("/conversations/test-id")

    assert response.status_code == 200
    assert response.json()["id"] == "test-id"

    mock_services["conversation"].get_conversation.assert_called_once_with(
        conversation_id="test-id",
        user_id="test-user-id",
    )


def test_get_nonexistent_conversation(mock_services):
    mock_services["conversation"].get_conversation.return_value = None

    response = client.get("/conversations/nonexistent")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Conversation not found"
    }


def test_get_models(mock_services):
    mock_services["chat"].get_models.return_value = [
        {"name": "qwen3:4b"}
    ]

    response = client.get("/conversations/models")

    assert response.status_code == 200
    assert response.json() == {
        "models": [{"name": "qwen3:4b"}]
    }

    mock_services["chat"].get_models.assert_called_once()


def test_get_models_ollama_unavailable(mock_services):
    mock_services["chat"].get_models.return_value = None

    response = client.get("/conversations/models")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Ollama service unavailable"
    }


def test_send_message(mock_services):
    conversation = SimpleNamespace(
        id="test-id",
        model="qwen3:4b",
        mode="/default",
    )

    mock_services["conversation"].get_conversation.return_value = conversation
    mock_services["conversation"].get_conversation_messages.return_value = []
    mock_services["chat"].send_message.return_value = "Hello!"

    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "Hello"},
    )

    assert response.status_code == 200
    assert response.json() == {"answer": "Hello!"}

    mock_services["chat"].send_message.assert_called_once_with(
        model="qwen3:4b",
        mode="/default",
        messages=[],
        prompt="Hello",
    )

    assert mock_services["conversation"].add_message.call_count == 2


def test_send_message_nonexistent_conversation(mock_services):
    mock_services["conversation"].get_conversation.return_value = None

    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "Hello"},
    )

    assert response.status_code == 404


def test_send_message_ollama_unavailable(mock_services):
    conversation = SimpleNamespace(
        id="test-id",
        model="qwen3:4b",
        mode="/default",
    )

    mock_services["conversation"].get_conversation.return_value = conversation
    mock_services["conversation"].get_conversation_messages.return_value = []
    mock_services["chat"].send_message.return_value = "ollama_unavailable"

    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "Hello"},
    )

    assert response.status_code == 503
    mock_services["conversation"].add_message.assert_not_called()


def test_send_message_empty_prompt(mock_services):
    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "   "},
    )

    assert response.status_code == 422


def test_set_mode(mock_services):
    conversation = SimpleNamespace(id="test-id")

    mock_services["conversation"].get_conversation.return_value = conversation
    mock_services["conversation"].update_conversation.return_value = conversation

    response = client.patch(
        "/conversations/test-id/mode",
        json={"mode": "/tutor"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Mode changed successfully"
    }


def test_set_mode_nonexistent_conversation(mock_services):
    mock_services["conversation"].update_conversation.return_value = None

    response = client.patch(
        "/conversations/test-id/mode",
        json={"mode": "/tutor"},
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Conversation not found"
    }


def test_set_mode_invalid_value(mock_services):
    response = client.patch(
        "/conversations/test-id/mode",
        json={"mode": "/invalid"},
    )

    assert response.status_code == 422


def test_set_model(mock_services):
    conversation = SimpleNamespace(id="test-id")

    mock_services["conversation"].get_conversation.return_value = conversation
    mock_services["chat"].validate_model.return_value = "success"

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "qwen3:4b"},
    )

    assert response.status_code == 200

    mock_services["chat"].validate_model.assert_called_once_with("qwen3:4b")
    mock_services["conversation"].update_conversation.assert_called_once_with(
        conversation_id="test-id",
        user_id="test-user-id",
        model="qwen3:4b",
    )


def test_set_model_invalid_model(mock_services):
    conversation = SimpleNamespace(id="test-id")

    mock_services["conversation"].get_conversation.return_value = conversation
    mock_services["chat"].validate_model.return_value = "invalid_model"

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "unknown-model"},
    )

    assert response.status_code == 400


def test_set_model_ollama_unavailable(mock_services):
    conversation = SimpleNamespace(id="test-id")

    mock_services["conversation"].get_conversation.return_value = conversation
    mock_services["chat"].validate_model.return_value = "ollama_unavailable"

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "qwen3:4b"},
    )

    assert response.status_code == 503


def test_set_model_nonexistent_conversation(mock_services):
    mock_services["conversation"].get_conversation.return_value = None

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "qwen3:4b"},
    )

    assert response.status_code == 404
    mock_services["chat"].validate_model.assert_not_called()


def test_clear_history(mock_services):
    mock_services["conversation"].clear_conversation_messages.return_value = True

    response = client.delete(
        "/conversations/test-id/messages"
    )

    assert response.status_code == 200


def test_clear_history_nonexistent_conversation(mock_services):
    mock_services["conversation"].clear_conversation_messages.return_value = False

    response = client.delete(
        "/conversations/test-id/messages"
    )

    assert response.status_code == 404


def test_delete_conversation(mock_services):
    mock_services["conversation"].delete_conversation.return_value = True

    response = client.delete("/conversations/test-id")

    assert response.status_code == 204
    assert response.content == b""


def test_delete_nonexistent_conversation(mock_services):
    mock_services["conversation"].delete_conversation.return_value = False

    response = client.delete("/conversations/test-id")

    assert response.status_code == 404

def test_resend_verification_success(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        email="test@test.com",
        is_verified=False,
    )

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_user

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.can_resend_code",
        lambda *args, **kwargs: True,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.create_code",
        lambda *args, **kwargs: "123456",
    )

    mock_send = MagicMock()

    monkeypatch.setattr(
        "api.routes.auth.EmailService.send_verification_email",
        mock_send,
    )

    response = client.post(
        "/auth/resend-verification",
        json={"email": "test@test.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "If the account requires verification, a new code will be sent."
    }

    mock_send.assert_called_once_with(
        to_email="test@test.com",
        code="123456",
    )


def test_resend_verification_cooldown(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        email="test@test.com",
        is_verified=False,
    )

    mock_db.execute.return_value.scalar_one_or_none.return_value = mock_user

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.can_resend_code",
        lambda *args, **kwargs: False,
    )

    response = client.post(
        "/auth/resend-verification",
        json={"email": "test@test.com"},
    )

    assert response.status_code == 429


def test_resend_verification_nonexistent_user(mock_db):
    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    response = client.post(
        "/auth/resend-verification",
        json={"email": "unknown@test.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "If the account requires verification, a new code will be sent."
    }

def test_login_unverified_user(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        is_verified=False,
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.authenticate_user",
        lambda *args, **kwargs: mock_user,
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "test@test.com",
            "password": "password123",
        },
    )

    assert response.status_code == 403
    assert response.json() == {
        "detail": "Please verify your email before logging in."
    }


def test_login_verified_user(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        is_verified=True,
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.authenticate_user",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.create_access_token",
        lambda data: "test-access-token",
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "test@test.com",
            "password": "password123",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "test-access-token",
        "token_type": "bearer",
    }

def test_verify_email_success(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        username="testuser",
        email="test@test.com",
        is_verified=False,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.validate_code",
        lambda *args, **kwargs: "valid",
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.verify_user_email",
        lambda self, user: setattr(user, "is_verified", True) or user,
    )

    response = client.post(
        "/auth/verify-email",
        json={
            "email": "test@test.com",
            "code": "123456",
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@test.com"
    assert response.json()["username"] == "testuser"


def test_verify_email_invalid_code(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        username="testuser",
        email="test@test.com",
        is_verified=False,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.validate_code",
        lambda *args, **kwargs: "invalid_code",
    )

    response = client.post(
        "/auth/verify-email",
        json={
            "email": "test@test.com",
            "code": "000000",
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Invalid verification code."
    }

def test_verify_email_nonexistent_user(mock_db, monkeypatch):
    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: None,
    )

    response = client.post(
        "/auth/verify-email",
        json={
            "email": "unknown@test.com",
            "code": "123456",
        },
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Invalid verification request."
    }

def test_verify_email_already_verified_user(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        username="testuser",
        email="test@test.com",
        is_verified=True,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: mock_user,
    )

    response = client.post(
        "/auth/verify-email",
        json={
            "email": "test@test.com",
            "code": "123456",
        },
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Email is already verified."
    }

def test_verify_email_expired_code(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        username="testuser",
        email="test@test.com",
        is_verified=False,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.validate_code",
        lambda *args, **kwargs: "expired_code",
    )

    response = client.post(
        "/auth/verify-email",
        json={
            "email": "test@test.com",
            "code": "123456",
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Verification code has expired."
    }

def test_verify_email_too_many_attempts(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        username="testuser",
        email="test@test.com",
        is_verified=False,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.validate_code",
        lambda *args, **kwargs: "too_many_attempts",
    )

    response = client.post(
        "/auth/verify-email",
        json={
            "email": "test@test.com",
            "code": "123456",
        },
    )

    assert response.status_code == 429
    assert response.json() == {
        "detail": "Too many failed attempts. Request a new code."
    }

def test_register_success(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        username="testuser",
        email="test@test.com",
        is_verified=False,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.create_user",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.create_code",
        lambda *args, **kwargs: "123456",
    )

    mock_send_email = MagicMock()

    monkeypatch.setattr(
        "api.routes.auth.EmailService.send_verification_email",
        mock_send_email,
    )

    response = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "test@test.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201
    assert response.json()["username"] == "testuser"
    assert response.json()["email"] == "test@test.com"

    mock_send_email.assert_called_once_with(
        to_email="test@test.com",
        code="123456",
    )

def test_register_duplicate_user(mock_db, monkeypatch):
    monkeypatch.setattr(
        "api.routes.auth.UserService.create_user",
        lambda *args, **kwargs: {
            "error": "Email already registered."
        },
    )

    response = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "test@test.com",
            "password": "password123",
        },
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Email already registered."
    }

def test_register_email_failure(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        username="testuser",
        email="test@test.com",
        is_verified=False,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.create_user",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.create_code",
        lambda *args, **kwargs: "123456",
    )

    monkeypatch.setattr(
        "api.routes.auth.EmailService.send_verification_email",
        MagicMock(side_effect=RuntimeError("Resend unavailable")),
    )

    response = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "test@test.com",
            "password": "password123",
        },
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Unable to send verification email. Please try again."
    }

    mock_db.rollback.assert_called_once()
    mock_db.delete.assert_called_once_with(mock_user)
    mock_db.commit.assert_called_once()

def test_register_invalid_data():
    response = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "not-an-email",
            "password": "password123",
        },
    )

    assert response.status_code == 422

def test_resend_verification_email_failure(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        email="test@test.com",
        is_verified=False,
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: mock_user,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.can_resend_code",
        lambda *args, **kwargs: True,
    )

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.create_code",
        lambda *args, **kwargs: "123456",
    )

    monkeypatch.setattr(
        "api.routes.auth.EmailService.send_verification_email",
        MagicMock(side_effect=RuntimeError("Resend unavailable")),
    )

    response = client.post(
        "/auth/resend-verification",
        json={"email": "test@test.com"},
    )

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Unable to send verification email. Please try again."
    }

    mock_db.rollback.assert_called_once()

def test_resend_verification_already_verified_user(mock_db, monkeypatch):
    mock_user = SimpleNamespace(
        id="user-123",
        email="test@test.com",
        is_verified=True,
    )

    monkeypatch.setattr(
        "api.routes.auth.UserService.get_user_by_email",
        lambda *args, **kwargs: mock_user,
    )

    mock_create_code = MagicMock()
    mock_send_email = MagicMock()

    monkeypatch.setattr(
        "api.routes.auth.VerificationService.create_code",
        mock_create_code,
    )

    monkeypatch.setattr(
        "api.routes.auth.EmailService.send_verification_email",
        mock_send_email,
    )

    response = client.post(
        "/auth/resend-verification",
        json={"email": "test@test.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "If the account requires verification, a new code will be sent."
    }

    mock_create_code.assert_not_called()
    mock_send_email.assert_not_called()

def test_resend_verification_invalid_email():
    response = client.post(
        "/auth/resend-verification",
        json={"email": "invalid-email"},
    )

    assert response.status_code == 422