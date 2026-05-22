"""
임베딩 및 인덱스 접근 헬퍼.

담당 역할:
- 벡터 검색에 쓰는 OpenAI 임베딩 어댑터 제공
- 도메인별 FAISS, BM25 인덱스 파일 존재 여부 검증
- 인덱스 경로 정책을 한 곳에서 관리

하지 않는 일:
- 검색 계획 수립
- 리랭크 로직 처리
- 질문 해석
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import List

from langchain_core.embeddings import Embeddings
from openai import OpenAI

from app.ai.sool_pipeline_v2.models import SoolDomain
from app.core.config import settings


log = logging.getLogger("uvicorn.error")
client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL,
)


class GmsEmbeddings(Embeddings):
    def __init__(self):
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self.dimensions = settings.OPENAI_EMBEDDING_DIM
        self.batch_size = settings.EMBEDDING_BATCH_SIZE
        self.max_retries = settings.EMBEDDING_MAX_RETRIES

    def embed_documents(self, texts: List[str]):
        all_embeddings = []
        for index in range(0, len(texts), self.batch_size):
            batch = texts[index:index + self.batch_size]
            for attempt in range(self.max_retries):
                try:
                    kwargs = {"model": self.model, "input": batch}
                    if self.dimensions:
                        kwargs["dimensions"] = self.dimensions
                    response = client.embeddings.create(**kwargs)
                    all_embeddings.extend([item.embedding for item in response.data])
                    break
                except Exception:
                    if attempt == self.max_retries - 1:
                        raise
                    time.sleep(2 ** attempt)
        return all_embeddings

    def embed_query(self, text: str):
        kwargs = {"model": self.model, "input": [text]}
        if self.dimensions:
            kwargs["dimensions"] = self.dimensions
        response = client.embeddings.create(**kwargs)
        return response.data[0].embedding


def ensure_indices(domain: str) -> None:
    missing = missing_index_paths(domain)
    if not missing:
        return

    missing_list = ", ".join(str(path) for path in missing)
    raise FileNotFoundError(
        f"{domain} RAG index files are missing: {missing_list}. "
        "Build them through the admin index endpoint before serving traffic."
    )


def build_domain_indices(domain: str) -> None:
    log.info("Building %s RAG index files.", domain)
    if domain == SoolDomain.MODERN:
        from app.ai.sool_pipeline.docs_embedder_nowadays import build_indices
    else:
        from app.ai.sool_pipeline.docs_embedder import build_indices

    build_indices()
    missing_after_build = missing_index_paths(domain)
    if missing_after_build:
        missing_list = ", ".join(str(path) for path in missing_after_build)
        raise FileNotFoundError(f"{domain} RAG index build finished but files are still missing: {missing_list}")


def missing_index_paths(domain: str) -> list[Path]:
    return [path for path in _expected_index_paths(domain) if not path.exists()]


def _expected_index_paths(domain: str) -> list[Path]:
    if domain == SoolDomain.MODERN:
        return [
            settings.modern_faiss_index_path,
            settings.modern_faiss_index_pkl_path,
            settings.modern_bm25_pkl_path,
        ]

    faiss_path, faiss_pkl_path = _traditional_faiss_paths()
    return [faiss_path, faiss_pkl_path, settings.bm25_pkl_path]


def _traditional_faiss_paths() -> tuple[Path, Path]:
    if settings.faiss_index_path:
        index_path = settings.faiss_index_path
        pkl_path = settings.faiss_index_pkl_path or index_path.with_suffix(".pkl")
        return index_path, pkl_path
    return settings.faiss_index_dir / "index.faiss", settings.faiss_index_dir / "index.pkl"
