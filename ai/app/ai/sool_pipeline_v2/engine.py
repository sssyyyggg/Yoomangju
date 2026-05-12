"""
v2 파이프라인 최상위 오케스트레이션.

담당 역할:
- v2 파이프라인의 도메인별 리소스 초기화
- 분석, 검색, 답변, 세션 갱신 흐름 조율
- 엔진 경계에서 기존 API 호환 유지

하지 않는 일:
- 저수준 질문 해석 규칙 처리
- 검색 및 리랭크 내부 구현
- 세부 답변 템플릿 작성
"""

from app.ai.sool_pipeline_v2.data import PipelineData


class SoolMasterEngineV2:
    def __init__(
        self,
        traditional_pipeline_data: PipelineData,
        modern_pipeline_data: PipelineData,
    ):
        self.traditional_pipeline_data = traditional_pipeline_data
        self.modern_pipeline_data = modern_pipeline_data


def get_engine_v2() -> SoolMasterEngineV2:
    raise RuntimeError("v2 엔진이 아직 연결되지 않았습니다. 런타임 연결 전에 v2 파이프라인 구현을 완료해야 합니다.")
