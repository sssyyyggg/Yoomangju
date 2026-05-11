import pymongo
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pandas as pd
import json
import os

from dotenv import load_dotenv

load_dotenv()

# ==========================================
# 1. MongoDB 설정 및 데이터 로드
# ==========================================
MONGO_HOST = os.getenv("MONGO_HOST", "localhost")
MONGO_PORT = os.getenv("MONGO_PORT", "27017")
MONGO_USER = os.getenv("MONGO_ROOT_USERNAME")
MONGO_PASSWORD = os.getenv("MONGO_ROOT_PASSWORD")

# TODO: 실제 MongoDB 주소, DB명, 컬렉션명으로 변경하세요!
# mongodb://[아이디]:[비밀번호]@localhost:27017/ 형식으로 작성합니다.
# 예시: 아이디가 root, 비밀번호가 1234 인 경우
MONGO_URI = (
    f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}"
    f"@{MONGO_HOST}:{MONGO_PORT}/"
)
DB_NAME = "chatbot_db"
COLLECTION_NAME = "recipe"

print("📡 MongoDB 연결 중...")
client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

# similar_recipes 필드가 존재하는 문서가 하나라도 있는지 확인합니다.
if collection.find_one({"similar_recipes": {"$exists": True}}):
    print("✅ 이미 유사도 군집 정보가 존재합니다. 전체 공정을 건너뜁니다.")
    client.close()
    exit()

print("📦 레시피 데이터 로드 중...")
recipes_cursor = collection.find({})
recipes_list = list(recipes_cursor)

if not recipes_list:
    print("❌ MongoDB에 레시피 데이터가 없습니다. 스크립트를 종료합니다.")
    exit()

print(f"✅ 총 {len(recipes_list)}개의 레시피 로드 완료!")

# ==========================================
# 2. 데이터 전처리 및 벡터화 준비 (디테일 쪼개기 반영)
# ==========================================
print("🧠 TF-IDF 벡터화 진행 중...")

recipe_ids = []
recipe_titles = []
documents = []
feature_sets = []

for r in recipes_list:
    recipe_ids.append(r['recipe_id'])
    recipe_titles.append(r.get('title', ''))

    # search_meta에서 핵심 특성 뽑아내기
    meta = r.get('search_meta', {})
    facets = meta.get('facets', {})

    # 🌟 수정됨: 몽고DB 필드명(ingredient_names) 우선 반영
    ingredients = meta.get('ingredient_names', meta.get('ingredients_flat', []))

    cat_grain = facets.get('category_grain') or ""
    cat_mash = facets.get('category_mash') or ""
    speed = facets.get('speed') or ""

    # 🌟 수정됨: 공정과 발효 일수를 각각 쪼개서 추출
    actions_list = []
    day_tokens = []

    for proc in r.get('process', []):
        actions_list.extend(proc.get('actions', []))

        f_days = proc.get('conditions', {}).get('fermentation_days', 0)
        if f_days > 0:
            day_tokens.append(f"발효_{f_days}일")

    # 문서 생성 (TF-IDF 가중치를 위해 중요 항목 반복 가능)
    doc_text = f"{cat_grain} {cat_grain} {cat_mash} {cat_mash} {speed} " + " ".join(day_tokens) + " " + " ".join(ingredients) + " " + " ".join(actions_list)
    documents.append(doc_text)

    # 비교를 위한 특성 집합(Set) 생성
    feature_set = set(ingredients)
    if cat_grain: feature_set.add(cat_grain)
    if cat_mash: feature_set.add(cat_mash)
    if speed: feature_set.add(speed)
    for dt in day_tokens: feature_set.add(dt)
    for action in set(actions_list): feature_set.add(action)
    feature_sets.append(feature_set)

# ==========================================
# 3. TF-IDF 계산 및 코사인 유사도 행렬 생성
# ==========================================
vectorizer = TfidfVectorizer()
tfidf_matrix = vectorizer.fit_transform(documents)

cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)
print("🧮 유사도 매트릭스 계산 완료!")

# ==========================================
# 4. 필터링 & 상위 10개 추출 및 MongoDB 업데이트
# ==========================================
print("💾 MongoDB 업데이트 시작...")

update_count = 0
for i in range(len(recipes_list)):
    current_id = recipe_ids[i]
    current_title = recipe_titles[i]
    current_features = feature_sets[i]

    # 내림차순 정렬 (점수가 높은 것부터 순서대로)
    similar_indices = cosine_sim[i].argsort()[::-1]

    # 🌟 수정됨: 10개를 담을 배열과 중복 검사용 집합
    top_10_similar_recipes = []
    seen_titles = set()

    for idx in similar_indices:
        target_id = recipe_ids[idx]
        target_title = recipe_titles[idx]
        score = float(cosine_sim[i][idx])
        target_features = feature_sets[idx]

        # ⛔ 조건 1: 자기 자신 건너뛰기
        if target_id == current_id:
            continue

        # ⛔ 조건 2: 기준 술과 이름이 완전히 같으면 건너뛰기 (ex. 과하주 검색 시 다른 과하주 배제)
        if target_title == current_title:
            continue

        # ⛔ 조건 3: 이미 추천 목록에 들어간 이름이면 건너뛰기 (ex. 이화주 중복 추천 방지)
        if target_title in seen_titles:
            continue

        # 🟢 위 조건을 모두 통과했다면 추천 목록에 추가
        seen_titles.add(target_title)

        # 교집합 (공통 재료/특징)
        matched_items = list(current_features.intersection(target_features))
        # 차집합 (추천 대상 레시피에만 있는 추가 재료/특징)
        missing_items = list(target_features - current_features)

        top_10_similar_recipes.append({
            "target_id": target_id,
            "target_title": target_title,
            "score": round(score, 2),
            "matched_items": matched_items,
            "missing_items": missing_items
        })

        # 🌟 수정됨: 10개가 꽉 차면 탐색 중지
        if len(top_10_similar_recipes) == 10:
            break

    # MongoDB에 업데이트 ($set)
    collection.update_one(
        {"recipe_id": current_id},
        {"$set": {"similar_recipes": top_10_similar_recipes}}
    )

    update_count += 1
    if update_count % 100 == 0:
        print(f"   ... {update_count}개 레시피 업데이트 완료")

print(f"🎉 모든 작업이 끝났습니다! 총 {update_count}개의 레시피에 군집 정보가 성공적으로 업데이트되었습니다.")
client.close()