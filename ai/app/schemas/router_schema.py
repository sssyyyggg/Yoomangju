from pydantic import BaseModel
from typing import Optional

class ChatRequest(BaseModel):
    prompt: str

class RouterResponse(BaseModel):
    intent: str
    confidence: float
    ai_answer: str