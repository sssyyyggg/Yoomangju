"""MongoDB-backed data loader for the AI pipeline."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from bson import ObjectId

from app.core.database import db_client


@dataclass(frozen=True)
class PipelineData:
    recipes: list[dict[str, Any]]
    sources: list[str] = field(default_factory=list)
    ingredients: list[str] = field(default_factory=list)


async def load_pipeline_data() -> PipelineData:
    """Load runtime recipe/source/ingredient data from MongoDB."""
    if db_client.db is None:
        raise RuntimeError("MongoDB is not connected. Pipeline data cannot be loaded.")

    recipes = await _load_collection_documents("recipe")
    sources = await _load_collection_names("sources")
    ingredients = await _load_collection_names("ingredients_dict")

    if not recipes:
        raise RuntimeError("MongoDB recipe collection is empty. Pipeline data cannot be loaded.")

    return PipelineData(
        recipes=recipes,
        sources=sources or _derive_sources_from_recipes(recipes),
        ingredients=ingredients or _derive_ingredients_from_recipes(recipes),
    )


async def _load_collection_documents(collection_name: str) -> list[dict[str, Any]]:
    cursor = db_client.db[collection_name].find({}, {"_id": 0})
    return [_json_safe_document(doc) async for doc in cursor]


async def _load_collection_names(collection_name: str) -> list[str]:
    documents = await _load_collection_documents(collection_name)
    names: list[str] = []
    for document in documents:
        for key in ("name", "title", "source", "book_name", "ingredient"):
            value = document.get(key)
            if isinstance(value, str) and value and value not in names:
                names.append(value)
                break
    return sorted(names, key=len, reverse=True)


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
