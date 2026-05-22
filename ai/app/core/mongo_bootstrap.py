"""서버 시작 시 MongoDB 기본 데이터를 자동 적재함."""

import json
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.database import db_client


BOOTSTRAP_COLLECTIONS = [
    {
        "collection": "recipe",
        "path": settings.traditional_dataset_path,
    },
    {
        "collection": "modern_recipe",
        "path": settings.modern_dataset_path,
    },
    {
        "collection": "sources",
        "path": settings.sources_dict_path,
    },
    {
        "collection": "modern_sources",
        "path": settings.sources_dict_path,
    },
    {
        "collection": "ingredients_dict",
        "path": settings.traditional_ingredient_dict_path,
    },
    {
        "collection": "modern_ingredients_dict",
        "path": settings.modern_ingredient_dict_path,
    },
]

INSERT_BATCH_SIZE = 500


async def bootstrap_mongo_data():
    """필수 컬렉션이 비어 있으면 JSON 파일에서 MongoDB로 적재함."""
    if db_client.db is None:
        print("MongoDB bootstrap skipped: MongoDB is not available.")
        return

    existing_collections = set(await db_client.db.list_collection_names())
    for target in BOOTSTRAP_COLLECTIONS:
        collection_name = target["collection"]
        json_path = target["path"]

        should_skip = await _has_collection_data(collection_name, existing_collections)
        if should_skip:
            print(f"MongoDB bootstrap skipped: {collection_name} already has data.")
            continue

        documents = _load_json_documents(json_path)
        if not documents:
            print(f"MongoDB bootstrap skipped: {collection_name} has empty source file.")
            continue

        inserted_count = await _insert_documents(collection_name, documents)
        print(f"MongoDB bootstrap inserted: {collection_name} {inserted_count} documents.")

    await ensure_mongo_indexes()


async def ensure_mongo_indexes():
    """Ensure indexes used by runtime recipe lookup and diagnostics."""
    if db_client.db is None:
        return

    await _ensure_recipe_indexes(db_client.db["recipe"], prefix="")
    await _ensure_recipe_indexes(db_client.db["modern_recipe"], prefix="modern_")
    ai_logs = db_client.db["ai_logs"]
    chat_lists = db_client.db["chat_lists"]
    await ai_logs.create_index("session_id", name="ai_logs_session_id_idx")
    await ai_logs.create_index("created_at", name="ai_logs_created_at_idx")
    await chat_lists.create_index("session_id", name="chat_lists_session_id_idx")
    await chat_lists.create_index("user_id", name="chat_lists_user_id_idx")
    await chat_lists.create_index("recipe_id", name="chat_lists_recipe_id_idx")


async def _ensure_recipe_indexes(collection, prefix: str):
    await collection.create_index("recipe_id", name=f"{prefix}recipe_id_idx")
    await collection.create_index("title", name=f"{prefix}title_idx")
    await collection.create_index("source", name=f"{prefix}source_idx")
    await collection.create_index([("title", 1), ("source", 1)], name=f"{prefix}title_source_idx")
    await collection.create_index("search_meta.ingredients_flat", name=f"{prefix}ingredients_flat_idx")


async def _has_collection_data(collection_name: str, existing_collections: set[str]) -> bool:
    """컬렉션이 있고 문서가 하나라도 있으면 True 반환함."""
    if collection_name not in existing_collections:
        return False

    collection = db_client.db[collection_name]
    return await collection.count_documents({}, limit=1) > 0


def _load_json_documents(path: Path) -> list[dict[str, Any]]:
    """JSON 파일을 MongoDB insert 가능한 document list로 변환함."""
    if not path.exists():
        raise FileNotFoundError(f"MongoDB bootstrap source not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        return [payload]
    raise ValueError(f"MongoDB bootstrap source must be object or list: {path}")


async def _insert_documents(collection_name: str, documents: list[dict[str, Any]]) -> int:
    """문서가 많아도 안전하게 나눠서 insert함."""
    collection = db_client.db[collection_name]
    inserted_count = 0

    for start in range(0, len(documents), INSERT_BATCH_SIZE):
        batch = documents[start:start + INSERT_BATCH_SIZE]
        if not batch:
            continue
        result = await collection.insert_many(batch)
        inserted_count += len(result.inserted_ids)

    return inserted_count
