"""정확 매칭이 어려운 질문용 임베딩 기반 의도 라우터."""

import hashlib
import json
from pathlib import Path

import numpy as np

from app.ai.sool_pipeline.embedder import GmsEmbeddings
from app.ai.sool_pipeline.types import RouteResult, SoolDomain, SoolIntent
from app.core.config import AI_DIR


class SemanticRouter:
    def __init__(
        self,
        threshold: float | None = None,
        cache_dir: str | Path | None = None,
        domain: str = SoolDomain.TRADITIONAL,
    ):
        self.embedder = GmsEmbeddings()
        self.domain = domain
        self.threshold = threshold if threshold is not None else self._default_threshold(domain)
        self.cache_dir = Path(cache_dir) if cache_dir else AI_DIR / "cache"
        suffix = "modern" if domain == SoolDomain.MODERN else "traditional"
        self.vectors_file = self.cache_dir / f"router_vectors_{suffix}.npy"
        self.intents_file = self.cache_dir / f"router_intents_{suffix}.json"
        self.hash_file = self.cache_dir / f"router_hash_{suffix}.json"
        self.intent_examples = self._intent_examples()
        self.vectors = []
        self.intents = []
        self._initialize_vectors()

    def route(self, query: str) -> RouteResult:
        query_vector = np.array(self.embedder.embed_query(query))
        best_intent = SoolIntent.UNKNOWN
        best_score = -1.0

        for i, vec in enumerate(self.vectors):
            score = self.cosine_similarity(query_vector, vec)
            if score > best_score:
                best_score = float(score)
                best_intent = self.intents[i]

        if best_score < self.threshold:
            return RouteResult(SoolIntent.UNKNOWN, best_score, router_type="SEMANTIC")

        return RouteResult(best_intent, best_score, router_type="SEMANTIC")

    def _initialize_vectors(self):
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        current_hash = self._get_examples_hash()

        if self.vectors_file.exists() and self.intents_file.exists() and self.hash_file.exists():
            try:
                saved_hash = json.loads(self.hash_file.read_text(encoding="utf-8")).get("hash")
                if saved_hash == current_hash:
                    self.vectors = np.load(self.vectors_file)
                    self.intents = json.loads(self.intents_file.read_text(encoding="utf-8"))
                    return
            except Exception:
                self.vectors = []
                self.intents = []

        texts = []
        intents = []
        for intent, examples in self.intent_examples.items():
            for text in examples:
                texts.append(text)
                intents.append(intent)

        if texts:
            self.vectors = np.array(self.embedder.embed_documents(texts))
            self.intents = intents
            np.save(self.vectors_file, self.vectors)
            self.intents_file.write_text(json.dumps(self.intents, ensure_ascii=False), encoding="utf-8")
            self.hash_file.write_text(json.dumps({"hash": current_hash}), encoding="utf-8")

    @staticmethod
    def _default_threshold(domain: str) -> float:
        return 0.4

    def _get_examples_hash(self):
        examples_str = json.dumps(self.intent_examples, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(examples_str.encode("utf-8")).hexdigest()

    def _intent_examples(self) -> dict[str, list[str]]:
        if self.domain == SoolDomain.MODERN:
            return {
                SoolIntent.RECOMMEND: [
                    "가을이랑 어울리는 현대주 추천해줘",
                    "맵쌀 느낌이 잘 드는 현대주 뭐 있어?",
                    "선물하기 좋은 현대주 찾아줘",
                    "초보자도 마시기 편한 현대주 추천해줘",
                    "한식이랑 잘 어울리는 현대주 뭐가 있어?",
                    "해산물이랑 잘 어울리는 현대주 뭐 있어?",
                    "고기랑 같이 마시기 좋은 현대주 추천해줘",
                    "회랑 어울리는 현대주 알려줘",
                    "매운 음식이랑 잘 맞는 현대주 찾아줘",
                    "안주랑 페어링 좋은 현대주 뭐가 있어?",
                    "도수가 너무 높지 않은 현대주 추천",
                    "향이 산뜻한 현대주로 골라줘",
                    "요즘 감성으로 마시기 좋은 현대주 추천해줘",
                    "입문용으로 좋은 현대주 리스트 보여줘",
                    "기념일에 마시기 좋은 분위기 있는 술 있어?",
                    "도수 낮고 달달한 현대주 추천해줘",
                    "상큼한 과일향 나는 술 뭐 있어?",
                    "가성비 좋은 현대주 추천 부탁해",
                    "도수가 쎈 술 위주로 알려줘",
                    "캠핑 가서 마시기 좋은 술 추천해줘",
                ],
                SoolIntent.COMPARE: [
                    "현대주 두 개 차이 비교해줘",
                    "A랑 B 현대주 중 뭐가 더 가볍게 마시기 좋아?",
                    "두 현대주의 공통점과 차이점 알려줘",
                    "이 술이랑 저 술 중에 뭐가 더 달아?",
                    "비슷한 가격대의 술들 비교해줘",
                    "도수 차이가 얼마나 나?",
                    "어느 게 더 대중적인 맛이야?",
                    "두 제품 중에 선물용으로 뭐가 더 나아?",
                ],
                SoolIntent.INGREDIENT_SEARCH: [
                    "맵쌀 들어간 현대주 찾아줘",
                    "과일 향 나는 현대주 뭐 있어?",
                    "국산 재료 강조한 현대주 알려줘",
                    "쌀 원료가 들어간 현대주 추천해줘",
                    "인공 감미료 없는 현대주 있어?",
                    "탄산 들어간 술들 찾아줘",
                    "누룩 대신 효모 쓴 술이 뭐야?",
                    "허브나 약재 들어간 술 추천해줘",
                ],
                SoolIntent.RECIPE_DETAIL: [
                    "이 현대주 특징 자세히 알려줘",
                    "이 제품 맛 설명해줘",
                    "도수랑 재료 정보 자세히 보여줘",
                    "어떤 스타일의 현대주인지 설명해줘",
                    "양조장 위치가 어디야?",
                    "유통기한이나 보관 방법 알려줘",
                ],
                SoolIntent.OUT_OF_DOMAIN: [
                    "집에 가고 싶다",
                    "퇴근하고 싶다",
                    "오늘 날씨 어때?",
                    "심심한데 뭐할까",
                    "주식 시장 전망 알려줘",
                    "파이썬 코딩하는 법 가르쳐줘",
                    "축구 경기 결과 어떻게 됐어?",
                    "나랑 놀자",
                    "배고픈데 뭐 먹지",
                    "게임 추천해줘",
                    "영어 번역해줘",
                    "집에 가고 싶음 ㅠㅠ",
                    "졸려 죽겠다",
                ],
                SoolIntent.GREETING: [
                    "안녕하세요",
                    "안녕",
                    "반갑습니다",
                    "너는 누구야?",
                    "이름이 뭐야?",
                    "하이",
                    "안녕 하세요",
                    "누구야 너",
                ],
                SoolIntent.HELP: [
                    "사용법 알려줘",
                    "어떻게 사용해?",
                    "도움말 보여줘",
                    "어떤 질문을 할 수 있어?",
                    "너가 할 수 있는 기능이 뭐야?",
                    "도와줘",
                    "도움말",
                ],
            }

        return {
             SoolIntent.RECOMMEND: [
                "여름에 어울리는 시원한 전통주 추천해줘",
                "초보자가 만들기 좋은 술 추천해줘",
                "어떤 술이 좋을지 추천해줘",
                "빠르게 만들 수 있는 술 알려줘",
                "금방 완성되는 전통주 뭐 있어?",
                "쉽게 빚을 수 있는 술 추천",
                "시간이 오래 걸리는 술은 뭐야?",
                "빠르게 만들 수 있는 술 뭐있어",
                "가을에 마시기 좋은 술은 뭐가 있어?",
                "달달한 맛이 강한 술 추천해줘",
                "단맛 나는 술 알려줘",
                "꽃향 나는 술 알려줘",
                "과일향 나는 전통주 추천해줘",
                "향이 좋은 술 뭐 있어?",
                "쓴맛이 적은 술 추천해줘",
                "부드러운 술 뭐가 있어?",
                "깔끔한 맛의 술 알려줘",
                "새콤달콤한 술 있어?",
                "봄에 마시기 좋은 술 뭐야?",
                "독하지 않은 술 위주로 알려줘",
                "몸에 좋은 약주 추천 부탁해",
                "입문자용 전통주 추천해줘",
                "초보자가 마시기 좋은 전통주 추천",
                "입문자가 빚기 좋은 전통주 알려줘",
                "처음 만들어보는 사람에게 추천하는 전통주",
                "중급자용 쉽고 빠른 전통주 추천해줘",
                "이거랑 비슷한 술 추천",
                "방금 그거랑 비슷한 전통주 알려줘",
                "빠른 쪽으로 비슷한 술 추천해줘",
                "비슷한 술 추천",
            ],
            SoolIntent.COMPARE: [
                "이화주랑 백하주의 차이가 뭐야",
                "두 술의 공통점과 차이점을 비교해줘",
                "A랑 B 중에 뭐가 더 만들기 쉬워",
                "이 두 술이 어떻게 달라?",
                "백하주와 이화주 비슷한 점은?",
                "문헌마다 레시피가 어떻게 달라?",
                "어떤 게 더 발효가 오래 걸려?",
                "재료 비율 차이가 뭐야?",
                "두 술 중에 더 대중적인 게 뭐야?",
            ],
            SoolIntent.INGREDIENT_SEARCH: [
                "찹쌀 들어가는 술 찾아줘",
                "물만 들어가는 레시피 있어?",
                "꿀 들어가는 술 알려줘",
                "과일 들어가는 전통주 추천해줘",
                "집에 멥쌀밖에 없는데 만들 수 있는 술 있어?",
                "몸에 좋은 약재가 들어가는 술 알려줘",
                "보리 들어가는 술 뭐야?",
                "누룩 없이 만드는 술도 있어?",
                "누룩 안 들어가는 레시피 알려줘",
                "멥쌀 안들어간 술 알려줘",
                "찹쌀 빼고 만드는 술 있어?",
                "멥쌀 없이 만들 수 있는 전통주 알려줘",
                "쌀 안 들어가는 술 있어?",
                "재료 없이 간단하게 만드는 술 있어?",
                "밀가루 들어가는 술 뭐 있어?",
            ],
            SoolIntent.RECIPE_DETAIL: [
                "이화주 빚는 방법 자세히 알려줘",
                "밑술이랑 덧술 비율이 어떻게 돼",
                "발효 기간은 며칠 정도 걸려",
                "제조 과정 설명해줘",
                "이 술의 특징이 뭐야?",
                "어떤 특징이 있는지 알려줘",
                "상세 정보가 궁금해",
                "이 술에 대해 설명해줘",
                "백화주 특징이 뭐야?",
                "이화주 만드는 법 알려줘",
                "숙성 기간이 얼마나 돼?",
                "도수가 얼마나 돼?",
                "어떤 문헌에 기록되어 있어?",
                "빚을 때 주의할 점 알려줘",
                "전통적인 제조 방식이 궁금해",
                "언제 빚는 게 가장 좋아?",
                "빚는 순서가 어떻게 되고 여름에 마시기에도 괜찮아?",
                "발효 온도나 습도 조절은 어떻게 해?",
            ],
            SoolIntent.OUT_OF_DOMAIN: [
                "집에 가고 싶다",
                "퇴근하고 싶다",
                "오늘 날씨 어때?",
                "심심한데 뭐할까",
                "주식 시장 전망 알려줘",
                "파이썬 코딩하는 법 가르쳐줘",
                "축구 경기 결과 어떻게 됐어?",
                "나랑 놀자",
                "배고픈데 뭐 먹지",
                "게임 추천해줘",
                "영어 번역해줘",
                "집에 가고 싶음 ㅠㅠ",
                "졸려 죽겠다",
            ],
            SoolIntent.GREETING: [
                "안녕하세요",
                "안녕",
                "반갑습니다",
                "너는 누구야?",
                "이름이 뭐야?",
                "하이",
                "안녕 하세요",
                "누구야 너",
            ],
            SoolIntent.HELP: [
                "사용법 알려줘",
                "어떻게 사용해?",
                "도움말 보여줘",
                "어떤 질문을 할 수 있어?",
                "너가 할 수 있는 기능이 뭐야?",
                "도와줘",
                "도움말",
            ],
        }

    @staticmethod
    def cosine_similarity(v1: np.ndarray, v2: np.ndarray) -> float:
        norm_v1 = np.linalg.norm(v1)
        norm_v2 = np.linalg.norm(v2)
        if norm_v1 == 0 or norm_v2 == 0:
            return 0.0
        return float(np.dot(v1, v2) / (norm_v1 * norm_v2))