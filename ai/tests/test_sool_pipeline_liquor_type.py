from app.ai.sool_pipeline.engine import SoolMasterEngine
from app.ai.sool_pipeline.session import SoolChatSession
from app.ai.sool_pipeline.types import SoolDomain
from app.services.chat_service import _normalize_liquor_type


def test_legacy_engine_forced_domain_overrides_question_keyword():
    engine = object.__new__(SoolMasterEngine)

    assert (
        engine.resolve_domain(
            "현대주 추천해줘",
            SoolChatSession(session_id="t1"),
            forced_domain=SoolDomain.TRADITIONAL,
        )
        == SoolDomain.TRADITIONAL
    )


def test_legacy_engine_forced_domain_overrides_session_domain():
    engine = object.__new__(SoolMasterEngine)
    session = SoolChatSession(session_id="t2", current_domain=SoolDomain.MODERN)

    assert (
        engine.resolve_domain(
            "추천해줘",
            session,
            forced_domain=SoolDomain.TRADITIONAL,
        )
        == SoolDomain.TRADITIONAL
    )


def test_chat_service_normalizes_liquor_type_for_legacy_pipeline():
    assert _normalize_liquor_type("modern") == SoolDomain.MODERN
    assert _normalize_liquor_type("traditional") == SoolDomain.TRADITIONAL
    assert _normalize_liquor_type(None) == SoolDomain.TRADITIONAL
