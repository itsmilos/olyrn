
from unittest.mock import MagicMock

import pytest

from services.chat_service import ChatService


@pytest.fixture
def chat_service(tmp_path, monkeypatch):
    mock_ai = MagicMock()

    mock_ai.model = "qwen3:4b"
    mock_ai.mode = "/default"

    monkeypatch.setattr(
        "services.chat_service.LocalAI",
        lambda: mock_ai
    )

    service = ChatService()
    service.manager.data_dir = tmp_path

    return service, mock_ai


def test_create_conversation(chat_service):
    service, mock_ai = chat_service

    conversation = service.create_conversation()

    assert conversation is not None
    assert conversation["model"] == "qwen3:4b"
    assert conversation["mode"] == "/default"

    saved = service.manager.load_conversation(conversation["id"])
    assert saved is not None


def test_load_conversation(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    result = service.load_conversation(conversation["id"])

    assert result is True


def test_load_nonexistent_conversation(chat_service):
    service, mock_ai = chat_service

    result = service.load_conversation("nonexistent-id")

    assert result is False
    mock_ai.load_conversation.assert_not_called()


def test_send_message(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    mock_ai.chat.return_value = "Hello!"
    mock_ai.messages = [
        {"role": "system", "content": "System prompt"},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
    ]

    answer = service.send_message(conversation["id"], "Hi")

    assert answer == "Hello!"
    mock_ai.chat.assert_called_once_with("Hi")

    saved = service.manager.load_conversation(conversation["id"])
    assert saved["messages"] == mock_ai.messages


def test_send_message_nonexistent_conversation(chat_service):
    service, mock_ai = chat_service

    result = service.send_message("nonexistent-id", "Hello")

    assert result == "not_found"
    mock_ai.chat.assert_not_called()


def test_send_message_ollama_unavailable(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    mock_ai.chat.return_value = None

    result = service.send_message(conversation["id"], "Hello")

    assert result == "ollama_unavailable"


def test_set_mode(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    mock_ai.mode = "/tutor"
    mock_ai.messages = [
        {"role": "system", "content": "You are a Python tutor."}
    ]

    result = service.set_mode(conversation["id"], "/tutor")

    assert result is True
    mock_ai.set_mode.assert_called_once_with("/tutor")

    saved = service.manager.load_conversation(conversation["id"])
    assert saved["mode"] == "/tutor"
    assert saved["messages"] == mock_ai.messages


def test_set_mode_nonexistent_conversation(chat_service):
    service, mock_ai = chat_service

    result = service.set_mode("nonexistent-id", "/tutor")

    assert result is False
    mock_ai.set_mode.assert_not_called()


def test_set_model(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    mock_ai.set_model.return_value = "success"
    mock_ai.model = "qwen3:8b"

    result = service.set_model(conversation["id"], "qwen3:8b")

    assert result == "success"
    mock_ai.set_model.assert_called_once_with("qwen3:8b")

    saved = service.manager.load_conversation(conversation["id"])
    assert saved["model"] == "qwen3:8b"


def test_set_model_invalid_model(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    mock_ai.set_model.return_value = "invalid_model"

    result = service.set_model(conversation["id"], "unknown-model")

    assert result == "invalid_model"

    saved = service.manager.load_conversation(conversation["id"])
    assert saved["model"] == "qwen3:4b"


def test_set_model_nonexistent_conversation(chat_service):
    service, mock_ai = chat_service

    result = service.set_model("nonexistent-id", "qwen3:8b")

    assert result == "not_found"
    mock_ai.set_model.assert_not_called()


def test_clear_history(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    mock_ai.messages = [
        {"role": "system", "content": "System prompt"}
    ]

    result = service.clear_history(conversation["id"])

    assert result is True
    mock_ai.clear_history.assert_called_once()

    saved = service.manager.load_conversation(conversation["id"])
    assert saved["messages"] == mock_ai.messages


def test_clear_history_nonexistent_conversation(chat_service):
    service, mock_ai = chat_service

    result = service.clear_history("nonexistent-id")

    assert result is False
    mock_ai.clear_history.assert_not_called()


def test_list_conversations(chat_service):
    service, mock_ai = chat_service

    first = service.manager.create_conversation("qwen3:4b", "/default")
    second = service.manager.create_conversation("qwen3:4b", "/tutor")

    service.manager.save_conversation(first)
    service.manager.save_conversation(second)

    conversations = service.list_conversations()

    assert len(conversations) == 2


def test_get_conversation(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    result = service.get_conversation(conversation["id"])

    assert result["id"] == conversation["id"]


def test_get_nonexistent_conversation(chat_service):
    service, mock_ai = chat_service

    result = service.get_conversation("nonexistent-id")

    assert result is None


def test_get_models(chat_service):
    service, mock_ai = chat_service

    mock_ai.get_models.return_value = [
        {"name": "qwen3:4b"},
        {"name": "qwen3:8b"},
    ]

    result = service.get_models()

    assert len(result) == 2
    mock_ai.get_models.assert_called_once()


def test_delete_conversation(chat_service):
    service, mock_ai = chat_service

    conversation = service.manager.create_conversation(
        "qwen3:4b", "/default"
    )
    service.manager.save_conversation(conversation)

    result = service.delete_conversation(conversation["id"])

    assert result is True
    assert service.manager.load_conversation(conversation["id"]) is None


def test_delete_nonexistent_conversation(chat_service):
    service, mock_ai = chat_service

    result = service.delete_conversation("nonexistent-id")

    assert result is False

def test_each_operation_uses_new_local_ai_instance(tmp_path, monkeypatch):
    first_ai = MagicMock()
    second_ai = MagicMock()

    first_ai.model = "qwen3:4b"
    first_ai.mode = "/default"

    second_ai.chat.return_value = "Hello!"
    second_ai.messages = [
        {"role": "system", "content": "System prompt"},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
    ]

    mock_local_ai = MagicMock(
        side_effect=[first_ai, second_ai]
    )

    monkeypatch.setattr(
        "services.chat_service.LocalAI",
        mock_local_ai
    )

    service = ChatService()
    service.manager.data_dir = tmp_path

    conversation = service.create_conversation()

    answer = service.send_message(conversation["id"], "Hi")

    assert answer == "Hello!"
    assert mock_local_ai.call_count == 2

    assert first_ai is not second_ai