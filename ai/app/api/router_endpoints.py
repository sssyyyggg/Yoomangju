from fastapi import APIRouter, HTTPException
from app.schemas.router_schema import ChatRequest, RouterResponse
from app.services.router_service import router_service

router = APIRouter()

@router.post("/route", response_model=RouterResponse)
async def route_prompt(request: ChatRequest):
    try:
        # 서비스 레이어 호출하여 의도 분류
        result = router_service.classify_intent(request.prompt)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))