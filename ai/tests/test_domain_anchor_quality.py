from app.ai.sool_pipeline.domain_router import augment_domain_anchor
from app.ai.sool_pipeline.query_analyzer import QueryAnalyzer as QueryAnalyzerV1
from app.ai.sool_pipeline.types import SoolDomain as SoolDomainV1
from app.ai.sool_pipeline_v2.analysis import AnalysisService
from app.ai.sool_pipeline_v2.data import PipelineData
from app.ai.sool_pipeline_v2.models import QueryType, SoolDomain
from app.ai.sool_pipeline_v2.retrieval import QueryAnalyzer as QueryAnalyzerV2
from app.ai.sool_pipeline_v2.session import SoolChatSessionV2


def _pipeline_data() -> PipelineData:
    return PipelineData(
        recipes=[
            {
                "recipe_id": "r1",
                "title": "basic",
                "source": "source",
                "search_meta": {"ingredients_flat": ["쌀", "술"]},
            }
        ],
        sources=["source"],
        ingredients=["쌀", "술"],
        mapping_data={},
        ingredient_alias_map={"쌀": "쌀", "술": "술"},
        ingredient_category_map={},
    )


def test_v1_adds_domain_anchor_for_retrieval_query():
    query, added = augment_domain_anchor("여름에 만들기 좋은 술 추천해줘", SoolDomainV1.TRADITIONAL)

    assert added is True
    assert query.endswith("전통주")


def test_v2_forced_domain_keeps_button_domain_and_augments_search_query():
    service = AnalysisService(_pipeline_data(), _pipeline_data())

    analysis, _ = service.analyze(
        "여름에 만들기 좋은 술 추천해줘",
        SoolChatSessionV2(session_id="s1"),
        forced_domain=SoolDomain.TRADITIONAL,
    )

    assert analysis.domain == SoolDomain.TRADITIONAL
    assert analysis.domain_anchor_added is True
    assert analysis.search_query.endswith("전통주")


def test_liquor_word_is_not_extracted_as_ingredient_in_v1_and_v2():
    v1 = QueryAnalyzerV1(["쌀", "술"])
    v2 = QueryAnalyzerV2(["쌀", "술"])

    assert "쌀" in v1.analyze("쌀로 만드는 술 추천")["positive"]
    assert "술" not in v1.analyze("쌀로 만드는 술 추천")["positive"]
    assert "쌀" in v2.analyze("쌀로 만드는 술 추천", QueryType.RECOMMEND)["positive"]
    assert "술" not in v2.analyze("쌀로 만드는 술 추천", QueryType.RECOMMEND)["positive"]
