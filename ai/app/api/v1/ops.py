"""운영용 인덱스 관리 API."""

from typing import Literal

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from app.ai.sool_pipeline.engine import reset_rag_engine_cache
from app.ai.sool_pipeline.index_manager import build_domain_indices
from app.ai.sool_pipeline.types import SoolDomain
from app.ai.sool_pipeline_v2.engine import refresh_engine_dictionaries_v2, reset_rag_engine_cache_v2
from app.core.config import settings


router = APIRouter()


class RebuildIndicesRequest(BaseModel):
    domain: Literal["traditional", "modern", "all"] = Field(
        default=SoolDomain.TRADITIONAL,
        description=(
            "재생성할 인덱스 범위입니다. "
            "`traditional`은 전통주 인덱스만, "
            "`modern`은 현대주 인덱스만, "
            "`all`은 두 도메인을 모두 재생성합니다."
        ),
    )


class RebuildIndicesResponse(BaseModel):
    status: str = Field(description="요청 처리 결과입니다. 성공 시 `ok`를 반환합니다.")
    domains: list[str] = Field(description="이번 요청에서 실제로 재생성한 도메인 목록입니다.")


class RefreshDictionariesRequest(BaseModel):
    domain: Literal["traditional", "modern", "all"] = Field(
        default="all",
        description="새로고침할 재료 사전 범위입니다.",
    )


class RefreshDictionariesResponse(BaseModel):
    status: str = Field(description="요청 처리 결과입니다. 성공 시 `ok`를 반환합니다.")
    domains: list[str] = Field(description="이번 요청에서 새로고침한 도메인 목록입니다.")


def _validate_admin_key(x_admin_key: str | None):
    expected = settings.ADMIN_API_KEY
    if expected and x_admin_key != expected:
        raise HTTPException(status_code=403, detail="Invalid admin API key.")


@router.post(
    "/indices/rebuild",
    response_model=RebuildIndicesResponse,
    summary="RAG 인덱스 생성/재생성",
    description=(
        "전통주/현대주 FAISS, BM25 인덱스 파일을 명시적으로 생성하거나 재생성합니다. "
        "운영 경로에서는 런타임 요청 중 자동 인덱스 생성을 하지 않으므로, "
        "데이터셋 변경이나 최초 배포 후 이 API로 인덱스를 준비해야 합니다.\n\n"
        "동작 순서:\n"
        "1. 요청한 도메인의 인덱스 파일을 생성합니다.\n"
        "2. 메모리에 올라간 RAG 엔진 캐시를 비웁니다.\n"
        "3. 다음 검색 요청부터 새 인덱스 파일을 다시 읽습니다.\n\n"
        "인증:\n"
        "- `ADMIN_API_KEY` 설정이 비어 있으면 헤더 없이 호출 가능합니다.\n"
        "- `ADMIN_API_KEY` 설정이 있으면 `x-admin-key` 헤더가 반드시 일치해야 합니다."
    ),
)
def rebuild_indices(
    request: RebuildIndicesRequest,
    x_admin_key: str | None = Header(
        default=None,
        description=(
            "운영용 관리자 키입니다. "
            "서버의 `ADMIN_API_KEY` 설정값이 존재할 때만 검증하며, "
            "설정값이 비어 있으면 생략 가능합니다."
        ),
    ),
):
    _validate_admin_key(x_admin_key)

    targets = [request.domain]
    if request.domain == "all":
        targets = [SoolDomain.TRADITIONAL, SoolDomain.MODERN]

    for domain in targets:
        build_domain_indices(domain)
        reset_rag_engine_cache(domain)

    return {
        "status": "ok",
        "domains": targets,
    }


@router.post(
    "/dictionaries/refresh",
    response_model=RefreshDictionariesResponse,
    summary="도메인별 재료 사전 메모리 캐시 새로고침",
    description=(
        "MongoDB의 `ingredients_dict`, `modern_ingredients_dict` 컬렉션에서 "
        "재료 별칭 사전을 다시 읽고 v2 엔진 캐시를 초기화합니다."
    ),
)
async def refresh_dictionaries(
    request: RefreshDictionariesRequest,
    x_admin_key: str | None = Header(default=None),
):
    _validate_admin_key(x_admin_key)

    domain = None if request.domain == "all" else request.domain
    refreshed = await refresh_engine_dictionaries_v2(domain)
    reset_rag_engine_cache_v2(domain)
    return {
        "status": "ok",
        "domains": refreshed,
    }
