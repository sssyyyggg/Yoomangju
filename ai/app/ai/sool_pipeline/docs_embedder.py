import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0]) == SCRIPT_DIR:
    sys.path.pop(0)

import json
import pickle
import hashlib

from tqdm import tqdm
from openai import OpenAI

from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_community.retrievers import BM25Retriever
from langchain_text_splitters import RecursiveCharacterTextSplitter

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../')))
from app.core.config import settings

# Traditional dataset embedder.
# Keep this file on final_DB.json. Use docs_embedder_nowadays.py for the modern
# product-catalog dataset so the two retrieval spaces remain isolated.

CHUNK_SIZE = 400  
CHUNK_OVERLAP = 50

from app.ai.sool_pipeline.embedder import GmsEmbeddings

def make_hash(text: str):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def _faiss_index_name() -> str:
    if not settings.faiss_index_path:
        return "index"
    index_path = settings.faiss_index_path
    pkl_path = settings.faiss_index_pkl_path or index_path.with_suffix(".pkl")
    if pkl_path.parent != index_path.parent or pkl_path.stem != index_path.stem:
        raise ValueError("FAISS_INDEX_PATH and FAISS_INDEX_PKL_PATH must share directory and stem")
    return index_path.stem


def build_indices():
    if not os.path.exists(settings.data_path):
        print(f"파일을 찾을 수 없습니다: {settings.data_path}")
        return

    with open(settings.data_path, "r", encoding="utf-8") as f:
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
        source = item.get("source") or item.get("book_name") or ""
        title = item.get("title", "")
        index_text = item.get("raw_text", {}).get("index_text", "")

        if not recipe_id or not index_text:
            continue

        page_content_base = (
            f"술 이름: {title}\n"
            f"출처: {source}\n"
            f"내용: {index_text}"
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

            all_docs.append(
                Document(
                    page_content=chunk,
                    metadata={
                        "recipe_id": recipe_id,
                        "title": title,
                        "source": source
                    }
                )
            )

    if not all_docs:
        print("생성된 문서 청크가 없습니다.")
        return

    # 인덱스 저장
    os.makedirs(settings.faiss_index_dir, exist_ok=True)
    embeddings = GmsEmbeddings()
    
    # FAISS 저장
    vectorstore = FAISS.from_documents(all_docs, embeddings)
    vectorstore.save_local(settings.faiss_index_dir, index_name=_faiss_index_name())

    # BM25 저장
    bm25_retriever = BM25Retriever.from_documents(all_docs)
    bm25_retriever.k = settings.BM25_K
    with open(settings.bm25_pkl_path, "wb") as f:
        pickle.dump(bm25_retriever, f)

    print(f"완료: 총 {len(all_docs)}개 청크 저장됨")

if __name__ == "__main__":
    build_indices()
