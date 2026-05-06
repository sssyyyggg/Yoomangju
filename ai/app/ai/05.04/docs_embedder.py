import os
import json
import pickle
import hashlib
import time
from typing import List

from tqdm import tqdm
from dotenv import load_dotenv
from openai import OpenAI

from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_community.retrievers import BM25Retriever
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

# 환경 변수 및 설정
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small" # 모델 고정

DATA_PATH = r"C:\Users\SSAFY\Desktop\newAI\S14P31S102\ai\data\processed\final_DB.json"
FAISS_INDEX_DIR = "./faiss_index"
BM25_PKL_PATH = "./bm25.pkl"

CHUNK_SIZE = 400  
CHUNK_OVERLAP = 50
BM25_K = 8

EMBEDDING_BATCH_SIZE = 100
EMBEDDING_MAX_RETRIES = 3

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY가 .env에 없습니다.")

client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

class GmsEmbeddings(Embeddings):
    def __init__(self):
        self.model = OPENAI_EMBEDDING_MODEL

    def embed_documents(self, texts: List[str]):
        all_embeddings = []
        for i in range(0, len(texts), EMBEDDING_BATCH_SIZE):
            batch = texts[i:i + EMBEDDING_BATCH_SIZE]
            for attempt in range(EMBEDDING_MAX_RETRIES):
                try:
                    res = client.embeddings.create(model=self.model, input=batch)
                    all_embeddings.extend([d.embedding for d in res.data])
                    break
                except Exception as e:
                    if attempt == EMBEDDING_MAX_RETRIES - 1: raise e
                    time.sleep(2 ** attempt)
        return all_embeddings

    def embed_query(self, text: str):
        res = client.embeddings.create(model=self.model, input=[text])
        return res.data[0].embedding

def make_hash(text: str):
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def build_indices():
    if not os.path.exists(DATA_PATH):
        print(f"파일을 찾을 수 없습니다: {DATA_PATH}")
        return

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    all_docs = []
    seen = set()

    # separators를 조절하여 문장 단위로 깔끔하게 잘리도록 설정
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    for item in tqdm(raw_data, desc="인덱싱 진행 중"):
        recipe_id = item.get("recipe_id", "")
        source = item.get("source", "")
        title = item.get("title", "")
        index_text = item.get("raw_text", {}).get("index_text", "")

        if not recipe_id or not index_text:
            continue

        # search_meta에서 검색에 유용한 필드 추출
        search_meta = item.get("search_meta", {})
        categories = search_meta.get("categories", [])
        ingredients_flat = search_meta.get("ingredients_flat", [])
        speed = search_meta.get("speed", "")

        page_content_base = (
            f"술 이름: {title}\n"
            f"출처: {source}\n"
            f"종류: {', '.join(categories)}\n"
            f"재료: {', '.join(ingredients_flat)}\n"
            f"발효속도: {speed}\n"
            f"내용:\n{index_text}"
        )

        # section 분리 로직 제거하고 통합 청크만 생성
        chunks = text_splitter.split_text(page_content_base)

        for chunk in chunks:
            chunk = chunk.strip()
            if not chunk: continue

            # 중복 체크
            dedup_key = make_hash(f"{recipe_id}:{chunk}")
            if dedup_key in seen: continue
            seen.add(dedup_key)

            # [변경포인트 3] Metadata 최소화 (Generation 시 MongoDB 조회용 recipe_id 위주)
            all_docs.append(
                Document(
                    page_content=chunk,
                    metadata={
                        "recipe_id": recipe_id,
                        "title": title
                    }
                )
            )

    if not all_docs:
        print("생성된 문서 청크가 없습니다.")
        return

    # 인덱스 저장
    os.makedirs(FAISS_INDEX_DIR, exist_ok=True)
    embeddings = GmsEmbeddings()
    
    # FAISS 저장
    vectorstore = FAISS.from_documents(all_docs, embeddings)
    vectorstore.save_local(FAISS_INDEX_DIR)

    # BM25 저장
    bm25_retriever = BM25Retriever.from_documents(all_docs)
    bm25_retriever.k = BM25_K
    with open(BM25_PKL_PATH, "wb") as f:
        pickle.dump(bm25_retriever, f)

    print(f"완료: 총 {len(all_docs)}개 청크 저장됨")

if __name__ == "__main__":
    build_indices()