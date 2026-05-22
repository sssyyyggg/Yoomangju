# FastAPI 엔드포인트에서 사용할 요청(Request) 및 응답(Response) 스키마 정의
from typing import List, Literal, Optional

from pydantic import AliasChoices, BaseModel, Field

class ChatRequest(BaseModel):
    user_id: int | None = None
    session_id: str
    question: str
    liquorType: Literal["traditional", "modern"] = Field(
        validation_alias=AliasChoices("liquorType", "liquor_type"),
    )

class ChatResponse(BaseModel):
    # session_id: str
    # recipe_id: str
    question: str
    answer: str
    # context_recipes: Optional[List[Dict[str, Any]]] = None
    llm_generated: bool
    is_followup: bool = False
    context_type: Optional[str] = None
    reference_recipe_ids: List[str] = Field(default_factory=list)
