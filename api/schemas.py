from pydantic import BaseModel
from typing import Literal

class MessageRequest(BaseModel):
    prompt: str

class ModeRequest(BaseModel):
    mode: Literal["/software", "/tutor", "/creative", "/default"]

class ModelRequest(BaseModel):
    model: str

class MessageItem(BaseModel):
    role: str
    content: str

class ConversationResponse(BaseModel):
    id: str
    created_at: str
    updated_at: str
    model: str
    mode: str
    messages: list[MessageItem]

class MessageResponse(BaseModel):
    answer: str

class ModelItem(BaseModel):
    name: str

class ModelsResponse(BaseModel):
    models: list[ModelItem]