import pymongo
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

# isSimulatable 필드가 존재하는 문서가 하나라도 있는지 확인합니다.
if collection.find_one({"isSimulatable": {"$exists": True}}):
    print("✅ 이미 시뮬레이션 메타 정보가 존재합니다. 전체 공정을 건너뜁니다.")
    client.close()
    exit()

print("📦 레시피 데이터 로드 중...")
recipes_list = list(collection.find({}))

if not recipes_list:
    print("❌ MongoDB에 레시피 데이터가 없습니다. 스크립트를 종료합니다.")
    exit()

# ==========================================
# 2. 데이터 검사 및 '별도 필드'로 물 누락 복원
# ==========================================
GRAIN_KEYWORDS = ['쌀', '멥쌀', '찹쌀', '보리', '밀', '수수', '조', '기장', '백미']

update_count = 0
simulatable_count = 0

print("🔍 데이터 검사 및 업데이트 시작...")

for r in recipes_list:
    recipe_id = r.get('recipe_id')

    # 🌟 핵심 수정: process 배열 안의 모든 단계에서 재료를 하나로 합칩니다.
    all_ingredients = []
    for process_step in r.get('process', []):
        all_ingredients.extend(process_step.get('ingredients', []))

    is_simulatable = True
    is_water_inferred = False
    has_water = False
    grain_sum = 0
    inferred_water_amount = 0.0

    # ⛔ 합친 재료가 아예 없으면 탈락
    if not all_ingredients:
        is_simulatable = False
    else:
        for ing in all_ingredients:
            name = ing.get('name', '')
            amount = ing.get('amount')

            # ⛔ 양(amount)이 누락되었거나 0인 재료가 있으면 탈락
            if amount is None or amount <= 0:
                is_simulatable = False
                break

            if '물' in name or '정제수' in name:
                has_water = True

            # 곡물량 총합 구하기
            if any(grain in name for grain in GRAIN_KEYWORDS):
                try:
                    grain_sum += float(amount)
                except (ValueError, TypeError):
                    pass

    # 💧 물 누락 추론 (원본 데이터 수정 없음)
    if is_simulatable and not has_water:
        if grain_sum > 0:
            inferred_water_amount = round(grain_sum * 1.1, 2)
            is_water_inferred = True
            print(f"   💡 [물 추론 완료] {r.get('title', recipe_id)} - 곡물합: {grain_sum}g -> 물 {inferred_water_amount}ml")
        else:
            is_simulatable = False

    # ==========================================
    # 3. MongoDB 업데이트 반영 ($set)
    # ==========================================
    update_fields = {
        "isSimulatable": is_simulatable,
        "isWaterInferred": is_water_inferred
    }

    if is_water_inferred:
        update_fields["inferredWaterAmount"] = inferred_water_amount

    collection.update_one(
        {"_id": r["_id"]},
        {"$set": update_fields}
    )

    update_count += 1
    if is_simulatable:
        simulatable_count += 1

print("==========================================")
print(f"🎉 작업 완료! 총 {update_count}개 레시피 검사 끝.")
print(f"✅ 시뮬레이션 가능: {simulatable_count}개")
print("==========================================")
client.close()