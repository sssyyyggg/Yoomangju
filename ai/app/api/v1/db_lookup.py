"""Swagger에서 MongoDB 기준 데이터를 조회하는 API."""

import re
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query

from app.core.database import db_client
from app.schemas.db_lookup import DbLookupResponse


router = APIRouter()


@router.get("/recipe", response_model=DbLookupResponse, summary="DB 조회 - 술 레시피 조회")
async def lookup_recipe(
    title: str | None = Query(default=None, description="술 title 포함 검색어. null이면 전체 조회합니다."),
    skip: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=1000, description="null이면 전체 반환합니다."),
):
    return await _lookup_collection(
        collection_name="recipe",
        search_field="title",
        keyword=title,
        skip=skip,
        limit=limit,
    )


@router.get("/sources", response_model=DbLookupResponse, summary="DB 조회 - 문헌 목록 조회")
async def lookup_sources(
    name: str | None = Query(default=None, description="책 이름 포함 검색어. null이면 전체 조회합니다."),
    skip: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=1000, description="null이면 전체 반환합니다."),
):
    return await _lookup_collection(
        collection_name="sources",
        search_field="name",
        keyword=name,
        skip=skip,
        limit=limit,
    )


@router.get("/ingredients-dict", response_model=DbLookupResponse, summary="DB 조회 - 재료명 사전 조회")
async def lookup_ingredients_dict(
    name: str | None = Query(default=None, description="재료명 포함 검색어. null이면 전체 조회합니다."),
    skip: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=1000, description="null이면 전체 반환합니다."),
):
    return await _lookup_collection(
        collection_name="ingredients_dict",
        search_field="name",
        keyword=name,
        skip=skip,
        limit=limit,
    )


async def _lookup_collection(
    collection_name: str,
    search_field: str,
    keyword: str | None,
    skip: int,
    limit: int | None,
) -> DbLookupResponse:
    if db_client.db is None:
        raise HTTPException(status_code=503, detail="MongoDB 연결이 준비되지 않았습니다.")

    collection = db_client.db[collection_name]
    query = _contains_query(search_field, keyword)
    count = await collection.count_documents(query)

    cursor = collection.find(query).skip(skip)
    if limit is not None:
        cursor = cursor.limit(limit)

    documents = [_serialize_mongo_doc(doc) async for doc in cursor]
    return DbLookupResponse(
        collection=collection_name,
        search_field=search_field,
        keyword=keyword,
        count=count,
        skip=skip,
        limit=limit,
        data=documents,
    )


def _contains_query(field: str, keyword: str | None) -> dict[str, Any]:
    if keyword is None or keyword.strip() == "":
        return {}
    return {field: {"$regex": re.escape(keyword.strip()), "$options": "i"}}


def _serialize_mongo_doc(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, list):
        return [_serialize_mongo_doc(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize_mongo_doc(item) for key, item in value.items()}
    return value
