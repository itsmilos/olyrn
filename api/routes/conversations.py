from services.chat_service import ChatService
from fastapi import APIRouter, HTTPException, Response, Depends
from api.dependencies import (
    get_conversation_service,
    get_current_user,
    get_chat_service,
)
from services.conversation_service import ConversationService
from database.models import User
from api.schemas import MessageRequest, ModeRequest, ModelRequest, ConversationResponse, MessageResponse, ModelsResponse



router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
)


@router.post("/", response_model=ConversationResponse, status_code=201)
def create_conversation(
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    conversation = conversation_service.create_conversation(
        user_id=current_user.id,
        model="qwen3:4b",
        mode="/default",
    )

    return conversation

@router.get("/", response_model=list[ConversationResponse])
def list_conversations(
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    conversations = conversation_service.get_user_conversations(
        user_id=current_user.id
    )

    return conversations

@router.get("/models", response_model=ModelsResponse)
def get_models(
    chat_service: ChatService = Depends(get_chat_service),
):
    models = chat_service.get_models()

    if models is None:
        raise HTTPException(
            status_code=503,
            detail="Ollama service unavailable",
        )

    return {"models": models}

@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    conversation = conversation_service.get_conversation(
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return conversation

@router.post("/{conversation_id}/messages", response_model=MessageResponse)
def send_message(
    conversation_id: str,
    request: MessageRequest,
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
    chat_service: ChatService = Depends(get_chat_service),
):
    conversation = conversation_service.get_conversation(
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    messages = conversation_service.get_conversation_messages(
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    answer = chat_service.send_message(
        model=conversation.model,
        mode=conversation.mode,
        messages=messages,
        prompt=request.prompt,
    )

    if answer == "ollama_unavailable":
        raise HTTPException(
            status_code=503,
            detail="Ollama service unavailable",
        )

    conversation_service.add_message(
        conversation_id=conversation_id,
        user_id=current_user.id,
        role="user",
        content=request.prompt,
    )

    conversation_service.add_message(
        conversation_id=conversation_id,
        user_id=current_user.id,
        role="assistant",
        content=answer,
    )

    return {"answer": answer}

@router.patch("/{conversation_id}/mode")
def set_mode(
    conversation_id: str,
    request: ModeRequest,
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    conversation = conversation_service.update_conversation(
        conversation_id=conversation_id,
        user_id=current_user.id,
        mode=request.mode,
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return {"message": "Mode changed successfully"}

@router.patch("/{conversation_id}/model")
def update_model(
    conversation_id: str,
    request: ModelRequest,
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
    chat_service: ChatService = Depends(get_chat_service),
):
    conversation = conversation_service.get_conversation(
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    result = chat_service.validate_model(request.model)

    if result == "ollama_unavailable":
        raise HTTPException(
            status_code=503,
            detail="Ollama service unavailable",
        )

    if result == "invalid_model":
        raise HTTPException(
            status_code=400,
            detail="Model is not available",
        )

    conversation_service.update_conversation(
        conversation_id=conversation_id,
        user_id=current_user.id,
        model=request.model,
    )

    return {"message": "Model updated successfully"}

@router.delete("/{conversation_id}/messages")
def clear_history(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    success = conversation_service.clear_conversation_messages(
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return {"message": "History cleared successfully"}

@router.delete("/{conversation_id}", status_code=204, response_class=Response)
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    success = conversation_service.delete_conversation(
        conversation_id=conversation_id,
        user_id=current_user.id,
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return Response(status_code=204)



