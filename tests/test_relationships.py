from database.models import User, Conversation, Message, VerificationCode
from datetime import datetime, timezone, timedelta

def test_user_conversation_message_relationships():
    user = User(
        username="relationship_test",
        email="relationship@test.com",
        hashed_password="test_hash",
    )

    conversation = Conversation(
        model="qwen3:4b",
        mode="/default",
    )

    message = Message(
        role="user",
        content="Hello OLYRN!",
    )

    user.conversations.append(conversation)
    conversation.messages.append(message)

    assert conversation.user == user
    assert len(user.conversations) == 1
    assert user.conversations[0] == conversation

    assert len(conversation.messages) == 1
    assert conversation.messages[0] == message
    assert message.conversation == conversation

    verification_code = VerificationCode(
        hashed_code="hashed_test_code",
        purpose="registration",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    )

    user.verification_codes.append(verification_code)

    assert verification_code.user == user
    assert len(user.verification_codes) == 1
    assert user.verification_codes[0] == verification_code