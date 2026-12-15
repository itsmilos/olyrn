from unittest.mock import MagicMock
import pytest
from services.chat_service import ChatService

@pytest.fixture
def chat_service(monkeypatch):
    mock_ai = MagicMock()

    mock_ai.messages = [
        {"role": "system", "content": "System prompt"}
    ]
    mock_ai.chat.return_value = "Hello!"

    monkeypatch.setattr(
        "services.chat_service.LocalAI",
        lambda model, mode: mock_ai,
    )

    service = ChatService()
    return service, mock_ai

def test_send_message(chat_service):
    service, mock_ai = chat_service

    messages = [
        MagicMock(role="user", content="Hi"),
        MagicMock(role="assistant", content="Hello!"),
    ]

    answer = service.send_message(
        model="qwen3:4b",
        mode="/default",
        messages=messages,
        prompt="How are you?",
    )

    assert answer == "Hello!"

    mock_ai.chat.assert_called_once_with("How are you?")

    assert mock_ai.messages == [
        {"role": "system", "content": "System prompt"},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
    ]

def test_send_message_ollama_unavailable(chat_service):
    service, mock_ai = chat_service

    mock_ai.chat.return_value = None

    result = service.send_message(
        model="qwen3:4b",
        mode="/default",
        messages=[],
        prompt="Hello!",
    )

    assert result == "ollama_unavailable"
    mock_ai.chat.assert_called_once_with("Hello!")