from pydantic import BaseModel

class MessageRequest(BaseModel):
   prompt: str

class ModeRequest(BaseModel):
   mode: str

class ModelRequest(BaseModel):
   model: str