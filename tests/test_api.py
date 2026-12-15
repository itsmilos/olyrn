
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.dependencies import (
    get_conversation_service,
    get_chat_service,
    get_current_user,
)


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
