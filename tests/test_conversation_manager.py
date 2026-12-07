
import pytest

from conversation_manager import ConversationManager


@pytest.fixture
def manager(tmp_path):
    conversation_manager = ConversationManager()
    conversation_manager.data_dir = tmp_path
    return conversation_manager


def test_create_conversation(manager):
    conversation = manager.create_conversation(
        model="qwen3:4b",
        mode="/default"
    )

    assert conversation is not None
    assert conversation["id"] is not None
    assert conversation["model"] == "qwen3:4b"
    assert conversation["mode"] == "/default"
    assert conversation["messages"] == []


def test_save_and_load_conversation(manager):
    conversation = manager.create_conversation(
        model="qwen3:4b",
        mode="/default"
    )

    manager.save_conversation(conversation)

    loaded_conversation = manager.load_conversation(
        conversation["id"]
    )

    assert loaded_conversation is not None
    assert loaded_conversation["id"] == conversation["id"]
    assert loaded_conversation["model"] == "qwen3:4b"


def test_load_nonexistent_conversation(manager):
    conversation = manager.load_conversation("nonexistent-id")

    assert conversation is None


def test_list_conversations(manager):
    first = manager.create_conversation("qwen3:4b", "/default")
    second = manager.create_conversation("qwen3:4b", "/tutor")

    manager.save_conversation(first)
    manager.save_conversation(second)

    conversations = manager.list_conversations()

    assert len(conversations) == 2


def test_delete_conversation(manager):
    conversation = manager.create_conversation(
        model="qwen3:4b",
        mode="/default"
    )

    manager.save_conversation(conversation)

    result = manager.delete_conversation(conversation["id"])

    assert result is True
    assert manager.load_conversation(conversation["id"]) is None


def test_delete_nonexistent_conversation(manager):
    result = manager.delete_conversation("nonexistent-id")

    assert result is False
