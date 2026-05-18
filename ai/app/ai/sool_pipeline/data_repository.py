"""MongoDB-backed data loader for the AI pipeline."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from bson import ObjectId
from pymongo.errors import PyMongoError

from app.ai.sool_pipeline.types import SoolDomain
from app.core.database import db_client
from app.core.errors import AIServiceError, ErrorCode


@dataclass(frozen=True)
class PipelineData:
    recipes: list[dict[str, Any]]
    sources: list[str] = field(default_factory=list)
    ingredients: list[str] = field(default_factory=list)


def recipe_collection_name(domain: str) -> str:
    if domain == SoolDomain.MODERN:
        return "modern_recipe"
    return "recipe"


async def load_pipeline_data(domain: str = SoolDomain.TRADITIONAL) -> PipelineData:
    """Load runtime pipeline data from MongoDB recipe documents."""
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
    )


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
