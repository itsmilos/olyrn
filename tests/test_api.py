
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from api.main import app


client = TestClient(app)


@pytest.fixture
def mock_service():
    with patch("api.routes.conversations.chat_service") as service:
        yield service


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_create_conversation(mock_service):
    mock_service.create_conversation.return_value = {
        "id": "test-id",
        "created_at": "2026-12-07T12:00:00",
        "updated_at": "2026-12-07T12:00:00",
        "model": "qwen3:4b",
        "mode": "/default",
        "messages": [],
    }

    response = client.post("/conversations/")

    assert response.status_code == 201
    assert response.json()["id"] == "test-id"


def test_list_conversations(mock_service):
    mock_service.list_conversations.return_value = []

    response = client.get("/conversations/")

    assert response.status_code == 200
    assert response.json() == []


def test_get_conversation(mock_service):
    mock_service.get_conversation.return_value = {
        "id": "test-id",
        "created_at": "2026-12-07T12:00:00",
        "updated_at": "2026-12-07T12:00:00",
        "model": "qwen3:4b",
        "mode": "/default",
        "messages": [],
    }

    response = client.get("/conversations/test-id")

    assert response.status_code == 200
    assert response.json()["id"] == "test-id"


def test_get_nonexistent_conversation(mock_service):
    mock_service.get_conversation.return_value = None

    response = client.get("/conversations/nonexistent")

    assert response.status_code == 404


def test_get_models(mock_service):
    mock_service.get_models.return_value = [
        {"name": "qwen3:4b"}
    ]

    response = client.get("/conversations/models")

    assert response.status_code == 200
    assert response.json() == {
        "models": [{"name": "qwen3:4b"}]
    }

def test_get_models_ollama_unavailable(mock_service):
    mock_service.get_models.return_value = None

    response = client.get("/conversations/models")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Ollama service unavailable"
    }


def test_send_message(mock_service):
    mock_service.send_message.return_value = "Hello!"

    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "Hello"},
    )

    assert response.status_code == 200
    assert response.json() == {"answer": "Hello!"}


def test_send_message_nonexistent_conversation(mock_service):
    mock_service.send_message.return_value = "not_found"

    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "Hello"},
    )

    assert response.status_code == 404


def test_send_message_ollama_unavailable(mock_service):
    mock_service.send_message.return_value = "ollama_unavailable"

    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "Hello"},
    )

    assert response.status_code == 503


def test_send_message_empty_prompt():
    response = client.post(
        "/conversations/test-id/messages",
        json={"prompt": "   "},
    )

    assert response.status_code == 422


def test_set_mode(mock_service):
    mock_service.set_mode.return_value = True

    response = client.patch(
        "/conversations/test-id/mode",
        json={"mode": "/tutor"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Mode changed successfully"
    }


def test_set_mode_nonexistent_conversation(mock_service):
    mock_service.set_mode.return_value = False

    response = client.patch(
        "/conversations/test-id/mode",
        json={"mode": "/tutor"},
    )

    assert response.status_code == 404


def test_set_mode_invalid_value():
    response = client.patch(
        "/conversations/test-id/mode",
        json={"mode": "/invalid"},
    )

    assert response.status_code == 422


def test_set_model(mock_service):
    mock_service.set_model.return_value = "success"

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "qwen3:4b"},
    )

    assert response.status_code == 200


def test_set_model_invalid_model(mock_service):
    mock_service.set_model.return_value = "invalid_model"

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "unknown-model"},
    )

    assert response.status_code == 400


def test_set_model_ollama_unavailable(mock_service):
    mock_service.set_model.return_value = "ollama_unavailable"

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "qwen3:4b"},
    )

    assert response.status_code == 503


def test_set_model_nonexistent_conversation(mock_service):
    mock_service.set_model.return_value = "not_found"

    response = client.patch(
        "/conversations/test-id/model",
        json={"model": "qwen3:4b"},
    )

    assert response.status_code == 404


def test_clear_history(mock_service):
    mock_service.clear_history.return_value = True

    response = client.delete(
        "/conversations/test-id/messages"
    )

    assert response.status_code == 200


def test_clear_history_nonexistent_conversation(mock_service):
    mock_service.clear_history.return_value = False

    response = client.delete(
        "/conversations/test-id/messages"
    )

    assert response.status_code == 404


def test_delete_conversation(mock_service):
    mock_service.delete_conversation.return_value = True

    response = client.delete("/conversations/test-id")

    assert response.status_code == 204
    assert response.content == b""


def test_delete_nonexistent_conversation(mock_service):
    mock_service.delete_conversation.return_value = False

    response = client.delete("/conversations/test-id")

    assert response.status_code == 404
