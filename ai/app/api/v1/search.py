from fastapi import APIRouter

router = APIRouter()

@router.get("/similarity")
async def search_similar_recipes(query: str, top_k: int = 5):
    """
    전통주 맛/향 키워드로 FAISS 인덱스를 검색해
    가장 의미적으로 비슷한 레시피를 0.1초 만에 즉각 반환합니다 (LLM 미사용).
    """
    # TODO: 1. query 텍스트를 임베딩 벡터로 변환 (embedder)
    # TODO: 2. FAISS 인덱스 조회 및 거리 계산
    # TODO: 3. MongoDB에서 레시피 메타정보 매핑해서 반환
    return {
        "query": query,
        "results": [
            {"recipe_id": "mock_id_1", "score": 0.98},
            {"recipe_id": "mock_id_2", "score": 0.85}
        ]
    }
