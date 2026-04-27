import numpy as np
from numpy.linalg import norm
from sentence_transformers import SentenceTransformer
from app.schemas.router_schema import RouterResponse

class SemanticRouterService:
    def __init__(self):
        # 한국어 성능이 검증된 모델 로드
        self.model = SentenceTransformer('jhgan/ko-sroberta-multitask')

        # 라우팅 의도별 예시 문장 (이 리스트를 늘릴수록 똑똑해집니다!)
        self.route_examples = {
            "RECOMMEND_RAG": [
                "비오는 날 마시기 좋은 전통주 추천해줘",
                "달달하고 도수 낮은 술 있어?",
                "선물용으로 좋은 이양주 찾아줘",
                "입문자가 마시기 편한 전통주 알려줘"
            ],
            "HISTORY_RAG": [
                "산가요록에 나오는 술의 특징이 뭐야?",
                "이화주는 언제부터 마셨어?",
                "조선시대 탁주 역사 알려줘",
                "수운잡방에 수록된 레시피 궁금해"
            ],
            "GENERAL_CHAT": [
                "안녕! 너 이름이 뭐야?",
                "오늘 날씨 참 좋다",
                "너무 고마워!",
                "반가워 챗봇아"
            ]
        }

        # 예시 문장들을 미리 벡터로 변환 (서버 기동 시 1회 수행)
        self.route_embeddings = {
            intent: self.model.encode(examples)
            for intent, examples in self.route_examples.items()
        }

    def _cosine_similarity(self, a, b):
        return np.dot(a, b) / (norm(a) * norm(b))

    def classify_intent(self, prompt: str) -> RouterResponse:
        query_embedding = self.model.encode(prompt)

        best_intent = "GENERAL_CHAT"
        highest_score = 0.0

        for intent, embeddings in self.route_embeddings.items():
            # 각 의도의 예시 문장들과 비교하여 가장 높은 유사도 선택
            max_sim = max([self._cosine_similarity(query_embedding, emb) for emb in embeddings])
            if max_sim > highest_score:
                highest_score = float(max_sim)
                best_intent = intent

        # 유사도 임계치 설정 (0.6 미만은 일반 대화로 폴백)
        if highest_score < 0.6:
            best_intent = "GENERAL_CHAT"

        return RouterResponse(
            intent=best_intent,
            confidence=round(highest_score, 4),
            ai_answer=f"🤖 AI 분석 결과: [{best_intent}] 의도로 파악되었습니다."
        )

# 서비스 인스턴스 생성 (다른 곳에서 import해서 사용)
router_service = SemanticRouterService()