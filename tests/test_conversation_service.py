from unittest.mock import MagicMock
from datetime import datetime, timezone
from database.models import User, Conversation, Message
from services.conversation_service import ConversationService


def test_create_conversation():
    db = MagicMock()
    service = ConversationService(db)

    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password="hashed_password",
    )

    conversation = service.create_conversation(
        user_id=user.id,
        model="qwen3:4b",
        mode="/default",
    )

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(db.add.call_args[0][0])

    assert isinstance(conversation, Conversation)
    assert conversation.user_id == user.id
    assert conversation.model == "qwen3:4b"
    assert conversation.mode == "/default"


def test_get_user_conversations():
    db = MagicMock()
    service = ConversationService(db)

    conversations = [
        Conversation(
            user_id="user-123",
            model="qwen3:4b",
            mode="/default",
        ),
        Conversation(
            user_id="user-123",
            model="qwen3:4b",
            mode="/software",
        ),
    ]

    result_mock = MagicMock()
    result_mock.scalars.return_value.all.return_value = conversations
    db.execute.return_value = result_mock

    result = service.get_user_conversations("user-123")

    db.execute.assert_called_once()
    assert len(result) == 2
    assert result == conversations


def test_get_conversation():
    db = MagicMock()
    service = ConversationService(db)

    conversation = Conversation(
        user_id="user-123",
        model="qwen3:4b",
        mode="/default",
    )

    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = conversation
    db.execute.return_value = result_mock

    result = service.get_conversation("conversation-123", "user-123")

    assert result == conversation
    db.execute.assert_called_once()


def test_get_conversation_not_owned_by_user():
    db = MagicMock()
    service = ConversationService(db)

    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = None
    db.execute.return_value = result_mock

    result = service.get_conversation("conversation-123", "user-456")

    assert result is None
    db.execute.assert_called_once()

def test_delete_conversation():
    db = MagicMock()
    service = ConversationService(db)

    conversation = Conversation(
        user_id="user-123",
        model="qwen3:4b",
        mode="/default",
    )

    service.get_conversation = MagicMock(return_value=conversation)

    result = service.delete_conversation("conversation-123", "user-123")

    assert result is True
    service.get_conversation.assert_called_once_with(
        "conversation-123", "user-123"
    )
    db.delete.assert_called_once_with(conversation)
    db.commit.assert_called_once()


def test_delete_conversation_not_found():
    db = MagicMock()
    service = ConversationService(db)

    service.get_conversation = MagicMock(return_value=None)

    result = service.delete_conversation("conversation-123", "user-456")

    assert result is False
    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_update_conversation_model():
    db = MagicMock()
    service = ConversationService(db)

    conversation = Conversation(
        user_id="user-123",
        model="qwen3:4b",
        mode="/default",
    )

    service.get_conversation = MagicMock(return_value=conversation)

    result = service.update_conversation(
        "conversation-123",
        "user-123",
        model="llama3:8b",
    )

    assert result.model == "llama3:8b"
    assert result.mode == "/default"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(conversation)

def test_update_conversation_mode():
    db = MagicMock()
    service = ConversationService(db)

    conversation = Conversation(
        user_id="user-123",
        model="qwen3:4b",
        mode="/default",
    )

    service.get_conversation = MagicMock(return_value=conversation)

    result = service.update_conversation(
        "conversation-123",
        "user-123",
        mode="/software",
    )

    assert result.model == "qwen3:4b"
    assert result.mode == "/software"
    db.commit.assert_called_once()

def test_update_conversation_not_found():
    db = MagicMock()
    service = ConversationService(db)

    service.get_conversation = MagicMock(return_value=None)

    result = service.update_conversation(
        "conversation-123",
        "user-456",
        model="llama3:8b",
    )

    assert result is None
    db.commit.assert_not_called()
    db.refresh.assert_not_called()

def test_add_message():
    db = MagicMock()
    service = ConversationService(db)

    conversation = Conversation(
        user_id="user-123",
        model="qwen3:4b",
        mode="/default",
    )

    conversation.updated_at = datetime.now(timezone.utc)

    service.get_conversation = MagicMock(return_value=conversation)

    old_updated_at = conversation.updated_at

    result = service.add_message(
        conversation_id="conversation-123",
        user_id="user-123",
        role="user",
        content="Hello OLYRN!",
    )

    assert isinstance(result, Message)
    assert result.conversation_id == conversation.id
    assert result.role == "user"
    assert result.content == "Hello OLYRN!"
    assert conversation.updated_at > old_updated_at

    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_add_message_not_owned_by_user():
    db = MagicMock()
    service = ConversationService(db)

    service.get_conversation = MagicMock(return_value=None)

    result = service.add_message(
        conversation_id="conversation-123",
        user_id="user-456",
        role="user",
        content="Unauthorized message",
    )

    assert result is None
    db.add.assert_not_called()
    db.commit.assert_not_called()

def test_get_conversation_messages():
    db = MagicMock()
    service = ConversationService(db)

    conversation = Conversation(
        user_id="user-123",
        model="qwen3:4b",
        mode="/default",
    )

    messages = [
        Message(role="user", content="Hello!"),
        Message(role="assistant", content="Hi!"),
    ]

    service.get_conversation = MagicMock(return_value=conversation)

    result_mock = MagicMock()
    result_mock.scalars.return_value.all.return_value = messages
    db.execute.return_value = result_mock

    result = service.get_conversation_messages(
        "conversation-123",
        "user-123",
    )

    assert result == messages
    assert len(result) == 2
    db.execute.assert_called_once()


def test_get_conversation_messages_not_owned_by_user():
    db = MagicMock()
    service = ConversationService(db)

    service.get_conversation = MagicMock(return_value=None)

    result = service.get_conversation_messages(
        "conversation-123",
        "user-456",
    )

    assert result is None
    db.execute.assert_not_called()


def test_clear_conversation_messages():
    db = MagicMock()
    service = ConversationService(db)

    conversation = Conversation(
        user_id="user-123",
        model="qwen3:4b",
        mode="/default",
    )

    conversation.messages = [
        Message(role="user", content="Hello!"),
        Message(role="assistant", content="Hi!"),
    ]

    service.get_conversation = MagicMock(return_value=conversation)

    result = service.clear_conversation_messages(
        "conversation-123",
        "user-123",
    )

    assert result is True
    assert len(conversation.messages) == 0
    db.commit.assert_called_once()


def test_clear_conversation_messages_not_owned_by_user():
    db = MagicMock()
    service = ConversationService(db)

    service.get_conversation = MagicMock(return_value=None)

    result = service.clear_conversation_messages(
        "conversation-123",
        "user-456",
    )

    assert result is False
    db.commit.assert_not_called()