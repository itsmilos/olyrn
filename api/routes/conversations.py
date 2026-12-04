from fastapi import APIRouter, HTTPException
from api.dependencies import chat_service
from api.schemas import MessageRequest, ModeRequest, ModelRequest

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

@router.get("/models")
def get_models():
    return {"models": chat_service.get_models()}

@router.get("/{conversation_id}")
def get_conversation(conversation_id):
    conversation = chat_service.get_conversation(conversation_id)

    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return conversation

@router.post("/{conversation_id}/messages")
def send_message(conversation_id: str, request: MessageRequest):
    answer = chat_service.send_message(conversation_id, request.prompt)

    if answer is None:
        raise HTTPException(status_code=404, detail="Can not send message")

    return {"answer": answer}

@router.patch("{conversation_id}/mode")
def set_mode(conversation_id: str, request: ModeRequest):
    success = chat_service.set_mode(conversation_id, request.mode)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")


    return {"message": "Mode changed successfully"}


@router.patch("/{conversation_id}/model")
def update_model(conversation_id: str, request: ModelRequest):
    success = chat_service.set_model(conversation_id, request.model)

    if not success:
        raise HTTPException(status_code=404, detail="Model not found")

    return {"message": "Model updated successfully"}

@router.delete("/{conversation_id}/messages")
def clear_history(conversation_id: str):
    success = chat_service.clear_history(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"message": "History cleared successfully"}

@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: str):
    success = chat_service.delete_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"message": "Conversation deleted successfully"}
