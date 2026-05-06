"""MongoDB 조회 API 응답 DTO 정의함."""

from typing import Any

from pydantic import BaseModel, Field


class DbLookupResponse(BaseModel):
    """컬렉션 조회 결과와 count를 같이 반환함."""

    collection: str
    search_field: str | None = None
    keyword: str | None = None
    count: int
    skip: int = 0
    limit: int | None = None
    data: list[dict[str, Any]] = Field(default_factory=list)
