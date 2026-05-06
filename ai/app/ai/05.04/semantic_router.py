import numpy as np
import os
import json
import hashlib
from typing import List, Tuple
from embedder import GmsEmbeddings
from router import SoolIntent, RouteResult

class SemanticRouter:
    def __init__(self, threshold: float = 0.5, cache_dir: str = "cache"):
        self.embedder = GmsEmbeddings()
        self.threshold = threshold
        self.cache_dir = cache_dir
        self.vectors_file = os.path.join(cache_dir, "router_vectors.npy")
        self.intents_file = os.path.join(cache_dir, "router_intents.json")
        self.hash_file = os.path.join(cache_dir, "router_hash.json")
        
        # 의도별 예시 문장들 (Utterances)
        # 나중에 데이터가 늘어나면 외부 JSON/DB에서 불러오도록 수정하시면 됩니다.
        self.intent_examples = {
            SoolIntent.RECOMMEND: [
                "여름에 어울리는 시원한 전통주 추천해줘",
                "여름에 마시기 좋은 술 알려줘",
                "부모님 선물용으로 고급스러운 술 없을까?",
                "달달하고 과일향 나는 술 마시고 싶어",
                "비 오는 날 파전이랑 같이 먹을 전통주 알려줘",
                "참외향이 나는 술 추천 좀 해줘",
                "초보자가 마시기 좋은 도수 낮은 술 찾아줘",
                "어떤 술이 좋을지 추천해줘",
                "빠르게 만들 수 있는 술 추천해줘",
                "금방 완성되는 전통주 뭐 있어?",
                "발효 빨리 되는 술 알려줘",
                "시간이 오래 걸리는 술은 뭐야?",
                "단양주로 쉽게 빚을 수 있는 술 추천",
            ],
            SoolIntent.COMPARE: [
                "이화주랑 백하주의 차이점이 뭐야?",
                "감홍로와 이강주의 공통점은?",
                "두 술의 도수랑 맛을 비교해줘",
                "이거랑 저거랑 어떤 게 더 달아?",
                "A랑 B중에 뭐가 더 만들기 쉬워?",
                "계미서랑 고사신서 이화주 차이점 알려줘"
            ],
            SoolIntent.INGREDIENT_SEARCH: [
                "찹쌀이 들어간 술 찾아줘",
                "누룩이랑 물만 들어가는 레시피 있어?",
                "포도당이 함유된 전통주 알려줘",
                "솔잎을 재료로 사용하는 술이 뭐야?",
                "멥쌀로 만드는 전통주 종류 알려줘",
                "동물성 재료 들어가는 술 있어?",
                "꿀들어간 술 알려줘",
                "과일 들어간 술 알려줘",
                "호랑이 뼈 들어간 술 있어?"
            ],
            SoolIntent.RECIPE_DETAIL: [
                "이화주 빚는 방법 자세히 설명해줘",
                "밑술이랑 덧술 용량 비율이 어떻게 돼?",
                "발효 기간은 며칠 정도 걸려?",
                "이 술 레시피 좀 알려줄래?",
                "담그는 과정이랑 필요한 도구 알려줘"
            ]
        }
        
        # 초기화 시점에 예시 문장들을 벡터화하여 캐싱 (FAISS 등 복잡한 벡터 DB 대신 간단한 numpy 활용)
        self.vectors = []
        self.intents = []
        
        self._initialize_vectors()
        
    def _get_examples_hash(self):
        # 예시 문장 내용이 변경되었는지 확인하기 위한 해시 생성
        examples_str = json.dumps(self.intent_examples, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(examples_str.encode('utf-8')).hexdigest()
        
    def _initialize_vectors(self):
        os.makedirs(self.cache_dir, exist_ok=True)
        current_hash = self._get_examples_hash()
        
        # 캐시 파일이 존재하고 내용(해시)이 변경되지 않았다면 캐시 로드
        if os.path.exists(self.vectors_file) and os.path.exists(self.intents_file) and os.path.exists(self.hash_file):
            try:
                with open(self.hash_file, 'r', encoding='utf-8') as f:
                    saved_hash = json.load(f).get("hash")
                    
                if saved_hash == current_hash:
                    self.vectors = np.load(self.vectors_file)
                    with open(self.intents_file, 'r', encoding='utf-8') as f:
                        self.intents = json.load(f)
                    print("[SemanticRouter] Loaded embedded vectors from cache.")
                    return
            except Exception as e:
                print(f"[SemanticRouter] Failed to load cache: {e}. Re-embedding...")

        # 캐시가 없거나 내용이 바뀌었다면 API를 통한 임베딩 호출
        print("[SemanticRouter] Embedding example utterances via API...")
        all_texts = []
        for intent, examples in self.intent_examples.items():
            for text in examples:
                all_texts.append(text)
                self.intents.append(intent)
                
        if all_texts:
            embeddings = self.embedder.embed_documents(all_texts)
            self.vectors = np.array(embeddings)
            
            # 임베딩 결과 캐시 저장
            np.save(self.vectors_file, self.vectors)
            with open(self.intents_file, 'w', encoding='utf-8') as f:
                json.dump(self.intents, f, ensure_ascii=False)
            with open(self.hash_file, 'w', encoding='utf-8') as f:
                json.dump({"hash": current_hash}, f)
            print("[SemanticRouter] Saved embedded vectors to cache.")
            
    def cosine_similarity(self, v1: np.ndarray, v2: np.ndarray) -> float:
        dot_product = np.dot(v1, v2)
        norm_v1 = np.linalg.norm(v1)
        norm_v2 = np.linalg.norm(v2)
        if norm_v1 == 0 or norm_v2 == 0:
            return 0.0
        return dot_product / (norm_v1 * norm_v2)
        
    def route(self, query: str) -> RouteResult:
        # 사용자의 질문을 벡터화
        query_vector = np.array(self.embedder.embed_query(query))
        
        best_intent = SoolIntent.UNKNOWN
        best_score = -1.0
        
        # 모든 예시 문장과의 코사인 유사도 계산하여 가장 높은 의도 찾기
        for i, vec in enumerate(self.vectors):
            score = self.cosine_similarity(query_vector, vec)
            if score > best_score:
                best_score = float(score) # numpy float 타입을 순수 python float로 변환
                best_intent = self.intents[i]
                
        # 유사도가 매우 낮으면(0.3 미만) 도메인 밖의 질문(날씨 등)으로 간주
        if best_score < 0.3:
            return RouteResult(intent=SoolIntent.OUT_OF_DOMAIN, confidence=best_score)
            
        # 유사도가 설정된 임계치(threshold)를 넘지 못하면 UNKNOWN으로 Fallback
        if best_score < self.threshold:
            return RouteResult(intent=SoolIntent.UNKNOWN, confidence=best_score)
            
        return RouteResult(intent=best_intent, confidence=best_score)
