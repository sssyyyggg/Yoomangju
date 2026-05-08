"""Build FAISS/BM25 indices for the modern product dataset.

This script intentionally does not reuse the traditional chunking strategy.
Modern records are short product catalog entries, so one product becomes one
Document.
"""

from __future__ import annotations

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0]) == SCRIPT_DIR:
    sys.path.pop(0)

import argparse
import hashlib
import json
import pickle
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever
from langchain_community.vectorstores import FAISS
from tqdm import tqdm

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))

from app.ai.sool_pipeline.embedder import GmsEmbeddings
from app.core.config import settings


LABEL_PRODUCT_NAME = "\uc81c\ud488\uba85"
LABEL_BREWERY = "\uc591\uc870\uc7a5"
LABEL_DESCRIPTION = "\uc81c\ud488 \uc124\uba85"
LABEL_INGREDIENTS = "\uc131\ubd84"
LABEL_ALCOHOL = "\ub3c4\uc218"
LABEL_SPECIAL_NOTE = "\ud2b9\uc774 \uc0ac\ud56d"
LABEL_DATASET = "\ub370\uc774\ud130\uc14b"
UNKNOWN_SOURCE = "\uc81c\uc870\uc0ac \ubbf8\uc0c1"


def make_hash(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def _line_value(index_text: str, label: str) -> str:
    prefix = f"{label}:"
    for line in index_text.splitlines():
        line = line.strip()
        if line.startswith(prefix):
            return line[len(prefix):].strip()
    return ""


def _normalise_source(item: dict[str, Any]) -> str:
    return item.get("source") or item.get("book_name") or UNKNOWN_SOURCE


def _ingredients_text(item: dict[str, Any]) -> str:
    ingredients = (item.get("search_meta") or {}).get("ingredients_flat") or []
    return ", ".join(str(value).strip() for value in ingredients if str(value).strip())


def build_modern_documents(raw_data: list[dict[str, Any]]) -> list[Document]:
    docs: list[Document] = []
    seen: set[str] = set()

    for item in tqdm(raw_data, desc="Building modern product documents"):
        recipe_id = str(item.get("recipe_id") or "").strip()
        title = str(item.get("title") or "").strip()
        raw_text = item.get("raw_text") or {}
        index_text = str(raw_text.get("index_text") or "").strip()

        if not recipe_id or not title or not index_text:
            continue

        source = _normalise_source(item)
        description = str(raw_text.get("trs_text") or "").strip()
        ingredients = _ingredients_text(item)
        alcohol = _line_value(index_text, LABEL_ALCOHOL)
        special_note = _line_value(index_text, LABEL_SPECIAL_NOTE)

        content_parts = [
            f"{LABEL_PRODUCT_NAME}: {title}",
            f"{LABEL_BREWERY}: {source}",
        ]
        if description:
            content_parts.append(f"{LABEL_DESCRIPTION}: {description}")
        if ingredients:
            content_parts.append(f"{LABEL_INGREDIENTS}: {ingredients}")
        if alcohol:
            content_parts.append(f"{LABEL_ALCOHOL}: {alcohol}")
        if special_note:
            content_parts.append(f"{LABEL_SPECIAL_NOTE}: {special_note}")
        content_parts.append(f"{LABEL_DATASET}: modern")

        page_content = "\n".join(content_parts)
        dedup_key = make_hash(f"{recipe_id}:{page_content}")
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        docs.append(
            Document(
                page_content=page_content,
                metadata={
                    "recipe_id": recipe_id,
                    "title": title,
                    "source": source,
                    "dataset_type": "modern",
                    "alcohol": alcohol or None,
                    "ingredients": ingredients,
                },
            )
        )

    return docs


def build_indices(
    dataset_path: Path | None = None,
    output_dir: Path | None = None,
    bm25_path: Path | None = None,
    dry_run: bool = False,
) -> list[Document]:
    dataset_path = dataset_path or settings.modern_dataset_path
    output_dir = output_dir or settings.modern_faiss_index_dir
    bm25_path = bm25_path or settings.modern_bm25_pkl_path
    index_name = settings.modern_faiss_index_name

    if not dataset_path.exists():
        raise FileNotFoundError(f"Modern dataset source not found: {dataset_path}")

    with open(dataset_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    if not isinstance(raw_data, list):
        raise ValueError(f"Modern dataset must be a list: {dataset_path}")

    docs = build_modern_documents(raw_data)
    if not docs:
        raise ValueError("No modern product documents were created.")

    if dry_run:
        print(f"Dry run complete: {len(docs)} documents would be indexed.")
        print(docs[0].page_content)
        return docs

    output_dir.mkdir(parents=True, exist_ok=True)
    embeddings = GmsEmbeddings()

    vectorstore = FAISS.from_documents(docs, embeddings)
    vectorstore.save_local(output_dir, index_name=index_name)

    bm25_retriever = BM25Retriever.from_documents(docs)
    bm25_retriever.k = settings.BM25_K
    with open(bm25_path, "wb") as f:
        pickle.dump(bm25_retriever, f)

    print(f"Modern index complete: {len(docs)} documents")
    print(f"FAISS: {output_dir / f'{index_name}.faiss'}")
    print(f"BM25: {bm25_path}")
    return docs


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build modern product FAISS/BM25 indices.")
    parser.add_argument("--dataset-path", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--bm25-path", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    build_indices(
        dataset_path=args.dataset_path,
        output_dir=args.output_dir,
        bm25_path=args.bm25_path,
        dry_run=args.dry_run,
    )
