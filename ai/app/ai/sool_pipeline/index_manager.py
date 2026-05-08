"""Index existence checks and optional development-time auto-build."""

from __future__ import annotations

import logging
from pathlib import Path

from app.ai.sool_pipeline.types import SoolDomain
from app.core.config import settings


log = logging.getLogger("uvicorn.error")


def ensure_indices(domain: str) -> None:
    """Ensure FAISS/BM25 files exist before a RAG engine is loaded."""
    missing = missing_index_paths(domain)
    if not missing:
        return

    if not settings.AUTO_BUILD_MISSING_INDICES:
        missing_list = ", ".join(str(path) for path in missing)
        raise FileNotFoundError(
            f"{domain} RAG index files are missing: {missing_list}. "
            "Run the embedder manually or set AUTO_BUILD_MISSING_INDICES=true for local development."
        )

    log.info("Missing %s RAG index files detected. Building indices now.", domain)
    if domain == SoolDomain.MODERN:
        from app.ai.sool_pipeline.docs_embedder_nowadays import build_indices

        build_indices()
    else:
        from app.ai.sool_pipeline.docs_embedder import build_indices

        build_indices()

    missing_after_build = missing_index_paths(domain)
    if missing_after_build:
        missing_list = ", ".join(str(path) for path in missing_after_build)
        raise FileNotFoundError(f"{domain} RAG index build finished but files are still missing: {missing_list}")


def missing_index_paths(domain: str) -> list[Path]:
    expected = _expected_index_paths(domain)
    return [path for path in expected if not path.exists()]


def _expected_index_paths(domain: str) -> list[Path]:
    if domain == SoolDomain.MODERN:
        return [
            settings.modern_faiss_index_path,
            settings.modern_faiss_index_pkl_path,
            settings.modern_bm25_pkl_path,
        ]

    faiss_path, faiss_pkl_path = _traditional_faiss_paths()
    return [
        faiss_path,
        faiss_pkl_path,
        settings.bm25_pkl_path,
    ]


def _traditional_faiss_paths() -> tuple[Path, Path]:
    if settings.faiss_index_path:
        index_path = settings.faiss_index_path
        pkl_path = settings.faiss_index_pkl_path or index_path.with_suffix(".pkl")
        return index_path, pkl_path
    return settings.faiss_index_dir / "index.faiss", settings.faiss_index_dir / "index.pkl"
