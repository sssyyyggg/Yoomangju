"""
구조화된 v2 파이프라인 패키지.

담당 역할:
- v2 파이프라인의 외부 진입점을 간결하게 노출
- 기존 파이프라인은 유지한 채 v2를 병행 개발

하지 않는 일:
- 요청 전체 오케스트레이션
- 데이터 로딩
- 검색 및 답변 생성 로직 처리
"""

from app.ai.sool_pipeline_v2.engine import SoolMasterEngineV2, get_engine_v2

__all__ = ["SoolMasterEngineV2", "get_engine_v2"]
