
import json
import requests
import pytest

from unittest.mock import MagicMock

from ai import LocalAI, MODES


# INITIALIZATION

def test_local_ai_initialization():
    ai = LocalAI()

    assert ai.model == "qwen3:4b"
    assert ai.mode == "/default"
    assert ai.messages == [
        {
            "role": "system",
            "content": MODES["/default"],
        }
    ]


# MODES

@pytest.mark.parametrize("mode", list(MODES.keys()))
def test_set_mode(mode):
    ai = LocalAI(mode=mode)

    assert ai.mode == mode
    assert ai.messages == [
        {
            "role": "system",
            "content": MODES[mode],
        }
    ]


def test_set_mode_resets_history():
    ai = LocalAI()

    ai.messages.extend([
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi"},
    ])

    ai.set_mode("/tutor")

    assert ai.mode == "/tutor"
    assert len(ai.messages) == 1
    assert ai.messages[0]["content"] == MODES["/tutor"]


def test_set_invalid_mode():
    ai = LocalAI()

    with pytest.raises(ValueError):
        ai.set_mode("/invalid")


# MODEL

def test_set_model_success(monkeypatch):
    ai = LocalAI()

    monkeypatch.setattr(
        ai,
        "get_models",
        lambda: [
            {"name": "qwen3:4b"},
            {"name": "llama3:8b"},
        ],
    )

    result = ai.set_model("llama3:8b")

    assert result == "success"
    assert ai.model == "llama3:8b"


def test_set_invalid_model(monkeypatch):
    ai = LocalAI()

    monkeypatch.setattr(
        ai,
        "get_models",
        lambda: [{"name": "qwen3:4b"}],
    )

    result = ai.set_model("nonexistent:model")

    assert result == "invalid_model"
    assert ai.model == "qwen3:4b"


def test_set_model_ollama_unavailable(monkeypatch):
    ai = LocalAI()

    monkeypatch.setattr(
        ai,
        "get_models",
        lambda: None,
    )

    result = ai.set_model("llama3:8b")

    assert result == "ollama_unavailable"
    assert ai.model == "qwen3:4b"


def test_chat_success(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.iter_lines.return_value = [
        json.dumps({
            "message": {"content": "Hello"},
            "done": False,
        }).encode(),

        json.dumps({
            "message": {"content": " world"},
            "done": False,
        }).encode(),

        json.dumps({
            "done": True,
        }).encode(),
    ]

    captured = {}

    def mock_post(url, **kwargs):
        captured["url"] = url
        captured["kwargs"] = {
            **kwargs,
            "json": {
                **kwargs["json"],
                "messages": list(kwargs["json"]["messages"]),
            },
        }

        return mock_response

    mock_post = MagicMock(side_effect=mock_post)

    monkeypatch.setattr("ai.requests.post", mock_post)

    answer = ai.chat("Hi")

    assert answer == "Hello world"

    assert ai.messages[-2] == {
        "role": "user",
        "content": "Hi",
    }

    assert ai.messages[-1] == {
        "role": "assistant",
        "content": "Hello world",
    }

    mock_response.raise_for_status.assert_called_once()
    mock_post.assert_called_once()

    assert captured["url"] == "http://localhost:11434/api/chat"

    kwargs = captured["kwargs"]

    assert kwargs["json"]["model"] == "qwen3:4b"
    assert kwargs["json"]["stream"] is True
    assert kwargs["stream"] is True
    assert kwargs["timeout"] == (10, 300)

    assert kwargs["json"]["messages"] == [
        {
            "role": "system",
            "content": MODES["/default"],
        },
        {
            "role": "user",
            "content": "Hi",
        },
    ]


def test_chat_empty_stream(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.iter_lines.return_value = []

    monkeypatch.setattr(
        "ai.requests.post",
        lambda *args, **kwargs: mock_response,
    )

    answer = ai.chat("Hello")

    assert answer is None

    assert ai.messages == [
        {
            "role": "system",
            "content": MODES["/default"],
        }
    ]

    mock_response.close.assert_called_once()


@pytest.mark.parametrize(
    "exception",
    [
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        requests.exceptions.RequestException,
    ],
)


def test_chat_request_errors(monkeypatch, exception):
    ai = LocalAI()

    def mock_post(*args, **kwargs):
        raise exception()

    monkeypatch.setattr("ai.requests.post", mock_post)

    answer = ai.chat("Hello")

    assert answer is None
    assert ai.messages == [
        {
            "role": "system",
            "content": MODES["/default"],
        }
    ]


def test_chat_http_error(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("500 Server Error")
    )

    monkeypatch.setattr(
        "ai.requests.post",
        lambda *args, **kwargs: mock_response,
    )

    answer = ai.chat("Hello")

    assert answer is None
    assert ai.messages == [
        {
            "role": "system",
            "content": MODES["/default"],
        }
    ]

    mock_response.raise_for_status.assert_called_once()


def test_chat_invalid_json(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.iter_lines.return_value = [b"invalid json"]

    monkeypatch.setattr(
        "ai.requests.post",
        lambda *args, **kwargs: mock_response,
    )

    answer = ai.chat("Hello")

    assert answer is None
    assert ai.messages == [
        {
            "role": "system",
            "content": MODES["/default"],
        }
    ]


# GET MODELS

def test_get_models_success(monkeypatch):
    ai = LocalAI()

    expected_models = [
        {"name": "qwen3:4b"},
        {"name": "llama3:8b"},
    ]

    mock_response = MagicMock()
    mock_response.json.return_value = {
        "models": expected_models,
    }

    mock_get = MagicMock(return_value=mock_response)

    monkeypatch.setattr("ai.requests.get", mock_get)

    models = ai.get_models()

    assert models == expected_models

    mock_get.assert_called_once_with(
        "http://localhost:11434/api/tags",
        timeout=(10, 30),
    )

    mock_response.raise_for_status.assert_called_once()


def test_get_models_empty(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.json.return_value = {"models": []}

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    assert ai.get_models() == []


@pytest.mark.parametrize(
    "exception",
    [
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        requests.exceptions.RequestException,
    ],
)
def test_get_models_request_errors(monkeypatch, exception):
    ai = LocalAI()

    def mock_get(*args, **kwargs):
        raise exception()

    monkeypatch.setattr("ai.requests.get", mock_get)

    assert ai.get_models() is None


def test_get_models_http_error(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("500 Server Error")
    )

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    assert ai.get_models() is None

    mock_response.raise_for_status.assert_called_once()


def test_get_models_invalid_json(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.json.side_effect = json.JSONDecodeError(
        "Invalid JSON",
        "invalid",
        0,
    )

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    assert ai.get_models() is None


# HISTORY

def test_clear_history():
    ai = LocalAI()

    ai.messages.extend([
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi"},
    ])

    ai.clear_history()

    assert ai.messages == [
        {
            "role": "system",
            "content": MODES["/default"],
        }
    ]


def test_get_status():
    ai = LocalAI()

    ai.messages.extend([
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi"},
    ])

    status = ai.get_status()

    assert status == {
        "model": "qwen3:4b",
        "mode": "/default",
        "messages": 3,
    }


def test_load_conversation():
    ai = LocalAI()

    conversation = {
        "model": "llama3:8b",
        "mode": "/software",
        "messages": [
            {
                "role": "system",
                "content": MODES["/software"],
            },
            {
                "role": "user",
                "content": "Write code",
            },
            {
                "role": "assistant",
                "content": "Sure",
            },
        ],
    }

    ai.load_conversation(conversation)

    assert ai.model == "llama3:8b"
    assert ai.mode == "/software"
    assert ai.messages == conversation["messages"]




def test_chat_incomplete_stream(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.iter_lines.return_value = [
        json.dumps({
            "message": {"content": "Partial answer"},
            "done": False,
        }).encode(),
    ]

    monkeypatch.setattr(
        "ai.requests.post",
        lambda *args, **kwargs: mock_response,
    )

    answer = ai.chat("Hello")

    assert answer is None
    assert len(ai.messages) == 1
    mock_response.close.assert_called_once()


def test_chat_ollama_error(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.iter_lines.return_value = [
        json.dumps({
            "error": "Model not found",
        }).encode(),
    ]

    monkeypatch.setattr(
        "ai.requests.post",
        lambda *args, **kwargs: mock_response,
    )

    answer = ai.chat("Hello")

    assert answer is None
    assert len(ai.messages) == 1
    mock_response.close.assert_called_once()


def test_chat_invalid_message_structure(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.iter_lines.return_value = [
        json.dumps({
            "message": "Invalid message",
            "done": False,
        }).encode(),
    ]

    monkeypatch.setattr(
        "ai.requests.post",
        lambda *args, **kwargs: mock_response,
    )

    answer = ai.chat("Hello")

    assert answer is None
    assert len(ai.messages) == 1
    mock_response.close.assert_called_once()


def test_chat_invalid_content_type(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.iter_lines.return_value = [
        json.dumps({
            "message": {"content": 123},
            "done": False,
        }).encode(),
    ]

    monkeypatch.setattr(
        "ai.requests.post",
        lambda *args, **kwargs: mock_response,
    )

    answer = ai.chat("Hello")

    assert answer is None
    assert len(ai.messages) == 1
    mock_response.close.assert_called_once()


def test_get_models_missing_models_key(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.json.return_value = {"version": "1.0"}

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    assert ai.get_models() is None


def test_get_models_invalid_models_type(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.json.return_value = {"models": "qwen3:4b"}

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    assert ai.get_models() is None


def test_get_models_invalid_model_entry(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.json.return_value = {
        "models": [
            {"name": "qwen3:4b"},
            "invalid-entry",
        ]
    }

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    assert ai.get_models() is None


def test_get_models_missing_model_name(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.json.return_value = {
        "models": [
            {"size": 2500000000}
        ]
    }

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    assert ai.get_models() is None

def test_set_model_invalid_model_entry(monkeypatch):
    ai = LocalAI()
    ai.get_models = lambda: [
        {"name": "qwen3:4b"},
        "invalid-entry",
    ]

    result = ai.set_model("qwen3:4b")

    assert result == "ollama_unavailable"
    assert ai.model == "qwen3:4b"


def test_set_model_missing_name(monkeypatch):
    ai = LocalAI()
    ai.get_models = lambda: [
        {"size": 2500000000},
    ]

    result = ai.set_model("qwen3:4b")

    assert result == "ollama_unavailable"
    assert ai.model == "qwen3:4b"


def test_set_model_empty_model_name(monkeypatch):
    ai = LocalAI()
    ai.get_models = lambda: [
        {"name": ""},
    ]

    result = ai.set_model("qwen3:4b")

    assert result == "ollama_unavailable"
    assert ai.model == "qwen3:4b"

def test_load_conversation_missing_model():
    ai = LocalAI()
    original_messages = ai.messages.copy()

    conversation = {
        "mode": "/tutor",
        "messages": [],
    }

    with pytest.raises(ValueError):
        ai.load_conversation(conversation)

    assert ai.model == "qwen3:4b"
    assert ai.mode == "/default"
    assert ai.messages == original_messages


def test_load_conversation_invalid_mode():
    ai = LocalAI()

    conversation = {
        "model": "qwen3:4b",
        "mode": "/unknown",
        "messages": [],
    }

    with pytest.raises(ValueError):
        ai.load_conversation(conversation)

    assert ai.model == "qwen3:4b"
    assert ai.mode == "/default"


def test_load_conversation_invalid_messages_type():
    ai = LocalAI()

    conversation = {
        "model": "qwen3:4b",
        "mode": "/tutor",
        "messages": "invalid",
    }

    with pytest.raises(ValueError):
        ai.load_conversation(conversation)

    assert ai.model == "qwen3:4b"
    assert ai.mode == "/default"


def test_load_conversation_invalid_message_structure():
    ai = LocalAI()

    conversation = {
        "model": "qwen3:4b",
        "mode": "/tutor",
        "messages": [
            {"role": "user", "content": "Hello"},
            {"role": "assistant"},
        ],
    }

    with pytest.raises(ValueError):
        ai.load_conversation(conversation)

    assert ai.model == "qwen3:4b"
    assert ai.mode == "/default"
    assert ai.messages == [
        {"role": "system", "content": MODES["/default"]}
    ]


def test_load_conversation_invalid_type():
    ai = LocalAI()

    with pytest.raises(ValueError):
        ai.load_conversation("invalid")

    assert ai.mode == "/default"


def test_load_conversation_missing_mode():
    ai = LocalAI()

    conversation = {
        "model": "qwen3:4b",
        "messages": [],
    }

    with pytest.raises(ValueError):
        ai.load_conversation(conversation)

    assert ai.mode == "/default"


def test_load_conversation_missing_system_message():
    ai = LocalAI()

    conversation = {
        "model": "qwen3:4b",
        "mode": "/tutor",
        "messages": [
            {"role": "user", "content": "Hello"}
        ],
    }

    with pytest.raises(ValueError):
        ai.load_conversation(conversation)

    assert ai.mode == "/default"


def test_load_conversation_invalid_role():
    ai = LocalAI()

    conversation = {
        "model": "qwen3:4b",
        "mode": "/tutor",
        "messages": [
            {"role": "system", "content": MODES["/tutor"]},
            {"role": "tool", "content": "Hello"},
        ],
    }

    with pytest.raises(ValueError):
        ai.load_conversation(conversation)

    assert ai.mode == "/default"

def test_get_models_closes_response(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.json.return_value = {
        "models": [{"name": "qwen3:4b"}]
    }

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    result = ai.get_models()

    assert result == [{"name": "qwen3:4b"}]
    mock_response.close.assert_called_once()


def test_get_models_closes_response_on_http_error(monkeypatch):
    ai = LocalAI()

    mock_response = MagicMock()
    mock_response.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("500 Server Error")
    )

    monkeypatch.setattr(
        "ai.requests.get",
        lambda *args, **kwargs: mock_response,
    )

    result = ai.get_models()

    assert result is None
    mock_response.close.assert_called_once()