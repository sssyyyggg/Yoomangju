"""
파이프라인 런타임 데이터 로딩.

담당 역할:
- 도메인별 레시피 문서를 MongoDB에서 로드
- 출처, 재료 같은 경량 런타임 목록 파생
- 엔진 초기화용 데이터 컨테이너 제공

하지 않는 일:
- 질문 해석
- 검색 실행
- 답변 생성
"""

from dataclasses import dataclass, field
from datetime import date, datetime
import json
from pathlib import Path
from typing import Any

from bson import ObjectId
from pymongo.errors import PyMongoError

from app.ai.sool_pipeline_v2.models import SoolDomain
from app.core.config import AI_DIR, settings
from app.core.database import db_client
from app.core.errors import AIServiceError, ErrorCode


@dataclass(frozen=True)
class PipelineData:
    recipes: list[dict[str, Any]]
    sources: list[str] = field(default_factory=list)
    ingredients: list[str] = field(default_factory=list)
    mapping_data: dict[str, Any] = field(default_factory=dict)


def recipe_collection_name(domain: str) -> str:
    if domain == SoolDomain.MODERN:
        return "modern_recipe"
    return "recipe"


async def load_pipeline_data(domain: str = SoolDomain.TRADITIONAL) -> PipelineData:
    if db_client.db is None:
        raise AIServiceError(ErrorCode.MONGO_UNAVAILABLE)

    try:
        collection_name = recipe_collection_name(domain)
        recipes = await _load_collection_documents(collection_name)
    except (PyMongoError, OSError) as exc:
        raise AIServiceError(ErrorCode.MONGO_UNAVAILABLE) from exc

    if not recipes:
        raise RuntimeError(f"MongoDB {collection_name} collection is empty. Pipeline data cannot be loaded.")

    return PipelineData(
        recipes=recipes,
        sources=_derive_sources_from_recipes(recipes),
        ingredients=_derive_ingredients_from_recipes(recipes),
        mapping_data=load_mapping_data(),
    )


def load_mapping_data() -> dict[str, Any]:
    mapping_path = _resolve_mapping_map_path()
    if not mapping_path or not mapping_path.exists():
        return {}
    try:
        return json.loads(mapping_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


async def _load_collection_documents(collection_name: str) -> list[dict[str, Any]]:
    cursor = db_client.db[collection_name].find({}, {"_id": 0})
    return [_json_safe_document(doc) async for doc in cursor]


def _derive_sources_from_recipes(recipes: list[dict[str, Any]]) -> list[str]:
    values = {
        recipe.get("source") or recipe.get("book_name")
        for recipe in recipes
        if recipe.get("source") or recipe.get("book_name")
    }
    return sorted(values, key=len, reverse=True)


def _derive_ingredients_from_recipes(recipes: list[dict[str, Any]]) -> list[str]:
    values: set[str] = set()
    for recipe in recipes:
        for ingredient in recipe.get("search_meta", {}).get("ingredients_flat", []):
            if ingredient:
                values.add(ingredient)
    return sorted(values, key=len, reverse=True)


def _json_safe_document(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, list):
        return [_json_safe_document(item) for item in value]
    if isinstance(value, dict):
        return {key: _json_safe_document(item) for key, item in value.items()}
    return value


def _resolve_mapping_map_path() -> Path | None:
    configured = settings.mapping_map_path()
    if configured:
        return configured
    default_path = AI_DIR / "data" / "raw" / "mapping_map.json"
    return default_path
