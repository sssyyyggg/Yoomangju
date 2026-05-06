# FastAPI 엔드포인트에서 사용할 요청(Request) 및 응답(Response) 스키마 정의
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class ChatRequest(BaseModel):
    session_id: str
    question: str

class ChatResponse(BaseModel):
    # session_id: str
    # recipe_id: str
    question: str
    answer: str
    # context_recipes: Optional[List[Dict[str, Any]]] = None
    llm_generated: bool
    is_followup: bool = False
    context_type: Optional[str] = None
    reference_titles: List[str] = Field(default_factory=list)
    reference_sources: List[str] = Field(default_factory=list)
