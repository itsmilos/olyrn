from database.models import User, Conversation, Message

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