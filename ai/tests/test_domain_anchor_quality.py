from app.ai.sool_pipeline_v2.analysis import AnalysisService
from app.ai.sool_pipeline_v2.data import PipelineData
from app.ai.sool_pipeline_v2.models import QueryType, SoolDomain
from app.ai.sool_pipeline_v2.retrieval import QueryAnalyzer as QueryAnalyzerV2, build_retrieval_plan
from app.ai.sool_pipeline_v2.session import SoolChatSessionV2


def _pipeline_data() -> PipelineData:
    return PipelineData(
        recipes=[
            {
                "recipe_id": "r1",
                "title": "basic",
                "source": "source",
                "search_meta": {"ingredients_flat": ["쌀", "술", "꿀", "멥쌀"]},
            }
        ],
        sources=["source"],
        ingredients=["쌀", "술", "꿀", "멥쌀"],
        mapping_data={},
        ingredient_alias_map={"쌀": "쌀", "술": "술", "꿀": "꿀", "멥쌀": "멥쌀"},
        ingredient_category_map={},
    )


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


def test_liquor_word_is_not_extracted_as_ingredient_in_v2():
    v2 = QueryAnalyzerV2(["쌀", "술"])

    assert "쌀" in v2.analyze("쌀로 만드는 술 추천", QueryType.RECOMMEND)["positive"]
    assert "술" not in v2.analyze("쌀로 만드는 술 추천", QueryType.RECOMMEND)["positive"]


def test_v2_ingredient_constraints_default_to_fresh_search_even_with_last_results():
    service = AnalysisService(_pipeline_data(), _pipeline_data())
    session = SoolChatSessionV2(session_id="s2")
    session.update_last_results(
        results=[{"recipe_id": "r1", "title": "basic", "source": "source", "domain": SoolDomain.TRADITIONAL}],
        intent=QueryType.RECOMMEND,
        query="초보 술 추천",
        domain=SoolDomain.TRADITIONAL,
    )

    analysis, _ = service.analyze(
        "꿀 들어가고 멥쌀 안들어가는 술 있어?",
        session,
        forced_domain=SoolDomain.TRADITIONAL,
    )
    plan = build_retrieval_plan(analysis)

    assert analysis.scope == "NONE"
    assert analysis.query_type == QueryType.INGREDIENT_SEARCH
    assert analysis.constraints.include_ingredients == ["꿀"]
    assert analysis.constraints.exclude_ingredients == ["멥쌀"]
    assert plan.candidate_strategy == "constrained"


def test_v2_explicit_context_keeps_ingredient_search_scoped_to_last_results():
    service = AnalysisService(_pipeline_data(), _pipeline_data())
    session = SoolChatSessionV2(session_id="s3")
    session.update_last_results(
        results=[{"recipe_id": "r1", "title": "basic", "source": "source", "domain": SoolDomain.TRADITIONAL}],
        intent=QueryType.RECOMMEND,
        query="초보 술 추천",
        domain=SoolDomain.TRADITIONAL,
    )

    analysis, _ = service.analyze(
        "이 중에서 꿀 들어가고 멥쌀 안들어가는 거 있어?",
        session,
        forced_domain=SoolDomain.TRADITIONAL,
    )
    plan = build_retrieval_plan(analysis)

    assert analysis.scope == "LAST_RESULTS"
    assert analysis.query_type == QueryType.INGREDIENT_SEARCH
    assert analysis.constraints.exclude_ingredients == ["멥쌀"]
    assert plan.candidate_strategy == "scoped_results_constrained"
