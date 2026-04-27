# FAISS 인덱스를 활용하여 질문 임베딩 벡터와 가장 유사한 문서를 검색하고 threshold 기반으로 필터링하는 파일입니다.
import os
import faiss
import pickle
import numpy as np
from app.core.config import settings

# 전역 인덱스와 문서 데이터 (실제 환경에 맞게 로드 로직 보강 필요)
try:
    if os.path.exists(settings.FAISS_INDEX_PATH) and os.path.exists(settings.FAISS_DOCS_PATH):
        index = faiss.read_index(settings.FAISS_INDEX_PATH)
        with open(settings.FAISS_DOCS_PATH, 'rb') as f:
            docs = pickle.load(f)
        print("FAISS index loaded")
    else:
        print("FAISS files not found, skipping load")
except Exception as e:
    print(f"FAISS index load error: {e}")
    index = None
    docs = []

def search_relevant_docs(embedding: list[float], top_k: int = 3, threshold: float = 0.9):
    """
    주어진 임베딩에 대해 유사도(score)가 threshold 이상인 문서를 반환합니다.
    (FAISS가 Cosine Similarity 인덱스라고 가정)
    """
    if index is None or not docs:
        return []
        
    query_vector = np.array([embedding], dtype=np.float32)
    distances, indices = index.search(query_vector, top_k)
    
    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx != -1 and dist >= threshold:
            results.append({
                "score": float(dist),
                "doc": docs[idx]
            })
    return results
