from app.ai.sool_pipeline_v2.analysis import AnalysisService
from app.ai.sool_pipeline_v2.answering import RatioCalculationService
from app.ai.sool_pipeline_v2.data import PipelineData
from app.ai.sool_pipeline_v2.models import QueryType, SoolDomain
from app.ai.sool_pipeline_v2.session import SoolChatSessionV2
from app.schemas.chat import ChatRequest


def _pipeline_data(recipes: list[dict], aliases: dict[str, str]) -> PipelineData:
    return PipelineData(
        recipes=recipes,
        sources=sorted({item.get("source") for item in recipes if item.get("source")}),
        ingredients=sorted({ing for item in recipes for ing in item.get("search_meta", {}).get("ingredients_flat", [])}, key=len, reverse=True),
        mapping_data={},
        ingredient_alias_map=aliases,
        ingredient_category_map={canonical: ("과일" if canonical in {"사과", "유자", "오미자"} else "약재" if canonical in {"누룩"} else "곡물") for canonical in aliases.values()},
    )


def test_session_switches_between_focus_and_result_set():
    session = SoolChatSessionV2(session_id="t1")

    session.update_last_results(
        results=[{"recipe_id": "r1", "title": "밀주", "source": "문헌A", "domain": SoolDomain.TRADITIONAL}],
        intent=QueryType.RECOMMEND,
        query="밀주 추천",
        domain=SoolDomain.TRADITIONAL,
    )

    assert session.current_focus == {}
    assert session.result_set["recipe_ids"] == ["r1"]

    session.update_current(
        recipe_id="r1",
        title="밀주",
        source="문헌A",
        intent=QueryType.SIMPLE_LOOKUP,
        query="밀주",
        domain=SoolDomain.TRADITIONAL,
    )

    assert session.current_focus["recipe_id"] == "r1"
    assert session.result_set == {}
    assert session.last_results == []


def test_analysis_normalizes_domain_specific_ingredient_alias():
    traditional = _pipeline_data(
        recipes=[
            {
                "recipe_id": "r1",
                "title": "이화주",
                "source": "문헌A",
                "search_meta": {"ingredients_flat": ["누룩", "쌀"]},
            }
        ],
        aliases={"누룩": "누룩", "곡자": "누룩", "쌀": "쌀"},
    )
    modern = _pipeline_data(
        recipes=[
            {
                "recipe_id": "m1",
                "title": "현대 막걸리",
                "source": "양조장A",
                "search_meta": {"ingredients_flat": ["입국", "정제수"]},
            }
        ],
        aliases={"입국": "입국", "정제수": "정제수"},
    )
    service = AnalysisService(traditional, modern)

    analysis, _ = service.analyze("곡자 안 들어가는 전통주 찾아줘", SoolChatSessionV2(session_id="t2"))

    assert analysis.domain == SoolDomain.TRADITIONAL
    assert analysis.query_type == QueryType.INGREDIENT_SEARCH
    assert analysis.constraints.exclude_ingredients == ["누룩"]


def test_recommend_with_attribute_stays_recommend():
    traditional = _pipeline_data(
        recipes=[{"recipe_id": "r1", "title": "송순주", "source": "문헌A", "search_meta": {"ingredients_flat": ["멥쌀"]}}],
        aliases={"멥쌀": "멥쌀"},
    )
    modern = _pipeline_data(
        recipes=[{"recipe_id": "m1", "title": "현대 막걸리", "source": "양조장A", "search_meta": {"ingredients_flat": ["사과"]}}],
        aliases={"사과": "사과"},
    )
    service = AnalysisService(traditional, modern)

    analysis, _ = service.analyze("도수 낮은 전통주 추천해줘", SoolChatSessionV2(session_id="t3"))

    assert analysis.query_type == QueryType.RECOMMEND

def test_forced_domain_overrides_question_keyword():
    traditional = _pipeline_data(
        recipes=[{"recipe_id": "r1", "title": "송순주", "source": "문헌A", "search_meta": {"ingredients_flat": ["멥쌀"]}}],
        aliases={"멥쌀": "멥쌀"},
    )
    modern = _pipeline_data(
        recipes=[{"recipe_id": "m1", "title": "현대 막걸리", "source": "양조장A", "search_meta": {"ingredients_flat": ["사과"]}}],
        aliases={"사과": "사과"},
    )
    service = AnalysisService(traditional, modern)

    analysis, _ = service.analyze(
        "현대주 추천해줘",
        SoolChatSessionV2(session_id="t4"),
        forced_domain=SoolDomain.TRADITIONAL,
    )

    assert analysis.domain == SoolDomain.TRADITIONAL


def test_chat_request_requires_liquor_type():
    request = ChatRequest(
        user_id=1,
        session_id="s1",
        question="추천해줘",
        liquorType="traditional",
    )

    assert request.liquorType == "traditional"

def test_ratio_calculation_preserves_mass_unit_from_anchor():
    service = RatioCalculationService()
    recipe = {
        "title": "이화주",
        "source": "문헌A",
        "process": [
            {
                "ingredients": [
                    {"name": "찹쌀", "amount": "500", "unit": "g"},
                    {"name": "누룩", "amount": "80", "unit": "g"},
                    {"name": "물", "amount": "600", "unit": "ml"},
                ]
            }
        ],
    }

    result = service.calculate("찹쌀 1kg 비율 계산해줘", recipe)

    assert result.answer_type == "ratio_scale_template"
    assert "- 원본 양: 0.5 kg" in result.answer
    assert "- 입력 양: 1 kg" in result.answer
    assert "- 누룩: 0.16 kg" in result.answer
    assert "- 물: 1200 ml" in result.answer


def test_ratio_calculation_preserves_volume_unit_from_anchor():
    service = RatioCalculationService()
    recipe = {
        "title": "이화주",
        "source": "문헌A",
        "process": [
            {
                "ingredients": [
                    {"name": "물", "amount": "750", "unit": "ml"},
                    {"name": "정제수", "amount": "250", "unit": "ml"},
                    {"name": "찹쌀", "amount": "500", "unit": "g"},
                ]
            }
        ],
    }

    result = service.calculate("물 1.5L에 맞춰 계산해줘", recipe)

    assert result.answer_type == "ratio_scale_template"
    assert "- 원본 양: 0.75 L" in result.answer
    assert "- 입력 양: 1.5 L" in result.answer
    assert "- 정제수: 0.5 L" in result.answer
    assert "- 찹쌀: 1000 g" in result.answer


def test_ratio_calculation_rejects_multiple_anchor_inputs():
    service = RatioCalculationService()
    recipe = {
        "title": "이화주",
        "source": "문헌A",
        "process": [
            {
                "ingredients": [
                    {"name": "찹쌀", "amount": "500", "unit": "g"},
                    {"name": "물", "amount": "600", "unit": "ml"},
                ]
            }
        ],
    }

    result = service.calculate("찹쌀 1kg, 물 2L 비율 계산해줘", recipe)

    assert result.answer_type == "ratio_unavailable"
    assert "기준 재료 한 가지만 입력" in result.answer