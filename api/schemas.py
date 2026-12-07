from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class MessageRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    prompt: str = Field(min_length=1, max_length=5000)

class ModeRequest(BaseModel):
    mode: Literal["/software", "/tutor", "/creative", "/default"]

class ModelRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    model: str = Field(min_length=1, max_length=100)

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