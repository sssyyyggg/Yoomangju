from fastapi import APIRouter

router = APIRouter()

@router.post("/dataset")
async def embed_dataset():
    """
    (관리자용) 준비된 레시피 원본 데이터(JSON 등)를 읽어와 전부 벡터로 만든 다음
    로컬 FAISS 인덱스에 넣고 파일로 덤프 저장합니다.
    """
    # TODO: 1. data/raw/ 에서 원본 데이터 읽어오기
    # TODO: 2. sentence-transformers 등으로 전체 임베딩 배열 생성
    # TODO: 3. vector_store (faiss.write_index) 로 파일 시스템에 덤프 저장
    return {"status": "success", "message": "새로운 데이터가 정상적으로 임베딩 및 인덱싱되었습니다."}
