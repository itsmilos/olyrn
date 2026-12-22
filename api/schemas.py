from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, EmailStr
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
    model_config = ConfigDict(from_attributes=True)

    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
    model: str
    mode: str
    messages: list[MessageItem]

class MessageResponse(BaseModel):
    answer: str

class ModelItem(BaseModel):
    name: str

class ModelsResponse(BaseModel):
    models: list[ModelItem]

class UserCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: EmailStr
    created_at: datetime

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"]

class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

class ResendVerificationRequest(BaseModel):
    email: EmailStr