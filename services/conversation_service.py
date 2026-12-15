from sqlalchemy import select
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from database.models import Conversation, Message

class ConversationService:
    def __init__(self, db: Session):
        self.db = db

    def create_conversation(self, user_id: str, model: str, mode: str):
        conversation = Conversation(
            user_id=user_id,
            model=model,
            mode=mode,
        )

        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)

        return conversation

    def get_user_conversations(self, user_id: str):
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        )

        result = self.db.execute(stmt)

        return result.scalars().all()

    def get_conversation(self, conversation_id: str, user_id: str):
        stmt = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )

        result = self.db.execute(stmt)

        return result.scalar_one_or_none()

    def delete_conversation(self, conversation_id: str, user_id: str):
        conversation = self.get_conversation(conversation_id, user_id)

        if conversation is None:
            return False

        self.db.delete(conversation)
        self.db.commit()

        return True

    def update_conversation(
            self,
            conversation_id: str,
            user_id: str,
            model: str | None = None,
            mode: str | None = None,
    ):
        conversation = self.get_conversation(conversation_id, user_id)

        if conversation is None:
            return None

        if model is not None:
            conversation.model = model

        if mode is not None:
            conversation.mode = mode

        self.db.commit()
        self.db.refresh(conversation)

        return conversation

    def add_message(
            self,
            conversation_id: str,
            user_id: str,
            role: str,
            content: str,
    ):
        conversation = self.get_conversation(conversation_id, user_id)

        if conversation is None:
            return None

        message = Message(
            conversation_id=conversation.id,
            role=role,
            content=content,
        )

        self.db.add(message)
        conversation.updated_at = datetime.now(timezone.utc)

        self.db.commit()
        self.db.refresh(message)

        return message

    def get_conversation_messages(self, conversation_id: str, user_id: str):
        conversation = self.get_conversation(conversation_id, user_id)

        if conversation is None:
            return None

        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )

        result = self.db.execute(stmt)

        return result.scalars().all()

    def clear_conversation_messages(self, conversation_id: str, user_id: str):
        conversation = self.get_conversation(conversation_id, user_id)

        if conversation is None:
            return False

        conversation.messages.clear()

        self.db.commit()

        return True