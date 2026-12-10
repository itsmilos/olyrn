from fastapi import APIRouter, HTTPException, Response, Depends
from api.dependencies import chat_service
from api.schemas import MessageRequest, ModeRequest, ModelRequest, ConversationResponse, MessageResponse, ModelsResponse
from sqlalchemy.orm import Session
from api.dependencies import get_db
from sqlalchemy import text

router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
)

@router.get("/db-test")
def test_database(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"database": "connected"}

@router.post("/", response_model=ConversationResponse, status_code=201)
def create_conversation():
    conversation = chat_service.create_conversation()
    return conversation

@router.get("/", response_model=list[ConversationResponse])
def list_conversations():
    conversations = chat_service.list_conversations()
    return conversations

@router.get("/models", response_model=ModelsResponse)
def get_models():
    models = chat_service.get_models()

    if models is None:
        raise HTTPException(
            status_code=503,
            detail="Ollama service unavailable"
        )

    return {"models": models}

@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id):
    conversation = chat_service.get_conversation(conversation_id)

    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return conversation

@router.post("/{conversation_id}/messages", response_model=MessageResponse)
def send_message(conversation_id: str, request: MessageRequest):
    answer = chat_service.send_message(conversation_id, request.prompt)

    if answer == "not_found":
        raise HTTPException(status_code=404, detail="Conversation not found")

    if answer == "ollama_unavailable":
        raise HTTPException(status_code=503, detail="Ollama service unavailable")

    return {"answer": answer}

@router.patch("/{conversation_id}/mode")
def set_mode(conversation_id: str, request: ModeRequest):
    success = chat_service.set_mode(conversation_id, request.mode)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")


    return {"message": "Mode changed successfully"}

@router.patch(
    "/{conversation_id}/model",
    responses={
        400: {"description": "Model not installed"},
        404: {"description": "Conversation not found"},
        503: {"description": "Ollama service unavailable"},
    }
)
def update_model(conversation_id: str, request: ModelRequest):
    result = chat_service.set_model(conversation_id, request.model)

    if result == "not_found":
        raise HTTPException(status_code=404, detail="Conversation not found")

    if result == "invalid_model":
        raise HTTPException(status_code=400, detail="Model not installed")

    if result == "ollama_unavailable":
        raise HTTPException(status_code=503, detail="Ollama service unavailable")

    return {"message": "Model updated successfully"}

@router.delete("/{conversation_id}/messages")
def clear_history(conversation_id: str):
    success = chat_service.clear_history(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"message": "History cleared successfully"}

@router.delete("/{conversation_id}", status_code=204, response_class=Response)
def delete_conversation(conversation_id: str):
    success = chat_service.delete_conversation(conversation_id)

    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")



