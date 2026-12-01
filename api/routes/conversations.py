from fastapi import APIRouter, HTTPException
from api.dependencies import chat_service

router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
)

@router.post("/")
def create_conversation():
    conversation = chat_service.create_conversation()
    return conversation

@router.get("/")
def list_conversations():
    conversations = chat_service.list_conversations()
    return conversations

@router.get("/{conversation_id}")
def get_conversation(conversation_id):
    conversation = chat_service.get_conversation(conversation_id)

    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return conversation
