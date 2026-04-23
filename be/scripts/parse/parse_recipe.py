import json
import os

def generate_final_erd_sql():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    ingredients_path = os.path.join(current_dir, 'ingredients_dict.json')
    final_db_path = os.path.join(current_dir, 'final_DB.json')
    save_path = os.path.join(current_dir, 'insert_master_data_final.sql')

    # 1. 재료(Ingredient) 데이터 로드 및 별칭 매핑 생성
    with open(ingredients_path, 'r', encoding='utf-8') as f:
        ingredients_data = json.load(f)

    ingredient_map = {} # 이름(또는 별칭) -> ingredient_id 매핑
    ingredient_inserts = []

    for idx, item in enumerate(ingredients_data, 1):
        main_name = item.get('name')
        aliases = item.get('aliases', []) # 별칭 목록 가져오기

        if main_name:
            # 표준 명칭 매핑
            ingredient_map[main_name] = idx

            # 💡 핵심 수정 사항: 별칭들도 모두 해당 ID로 매핑
            if isinstance(aliases, list):
                for alias in aliases:
                    if alias:
                        ingredient_map[alias] = idx

            # SQL 생성 (표준 명칭으로 저장)
            safe_name = str(main_name).replace("'", "''")
            sql = f"INSERT INTO ingredients (ingredient_id, name) VALUES ({idx}, '{safe_name}');"
            ingredient_inserts.append(sql)

    # 2. 레시피 및 매핑 데이터 파싱
    with open(final_db_path, 'r', encoding='utf-8') as f:
        recipes_data = json.load(f)

    recipe_inserts = []
    mapping_inserts = []
    mapping_id_counter = 1

    for r_idx, recipe in enumerate(recipes_data, 1):
        # --- Recipe 테이블 데이터 추출 ---
        mapping_key = recipe.get('recipe_id', '')
        title = recipe.get('title', '').replace("'", "''")

        era = recipe.get('era') or ''
        country = recipe.get('country') or ''
        region = recipe.get('region') or ''

        facets = recipe.get('search_meta', {}).get('facets', {})
        category_type = facets.get('category_type', '')
        category_grain = facets.get('category_grain', '')
        category_mash = facets.get('category_mash', '')

        raw_season = recipe.get('season', '')
        season = ",".join(raw_season) if isinstance(raw_season, list) else (raw_season if raw_season else '')

        # Recipe INSERT
        recipe_sql = (
            f"INSERT INTO recipes (recipe_id, mapping_key, title, category_type, category_grain, category_mash, season, era, country, region) "
            f"VALUES ({r_idx}, '{mapping_key}', '{title}', '{category_type}', '{category_grain}', '{category_mash}', '{season}', '{era}', '{country}', '{region}');"
        )
        recipe_inserts.append(recipe_sql)

        # --- Recipe_Ingredients 매핑 (ingredients_flat 기반) ---
        # 이 부분에서 ingredient_map을 통해 별칭이 자동으로 표준 ID로 변환됩니다.
        ingredients_flat = recipe.get('search_meta', {}).get('ingredients_flat', [])

        # 중복 매핑 방지를 위해 처리된 ID 세트 (한 레시피에 별칭과 진명이 같이 올 경우 대비)
        processed_ing_ids = set()

        for ing_name in ingredients_flat:
            ing_id = ingredient_map.get(ing_name)

            if ing_id:
                # 이미 해당 ID의 재료가 등록되었다면 스킵 (별칭/진명 중복 처리 방지)
                if ing_id in processed_ing_ids:
                    continue

                amount = 0
                unit = ''

                mapping_sql = (
                    f"INSERT INTO recipe_ingredients (recipe_ingredients_id, recipe_id, ingredient_id, amount, unit) "
                    f"VALUES ({mapping_id_counter}, {r_idx}, {ing_id}, {amount}, '{unit}');"
                )
                mapping_inserts.append(mapping_sql)
                processed_ing_ids.add(ing_id)
                mapping_id_counter += 1
            else:
                print(f"⚠️ 매핑 누락: '{ing_name}' 재료가 ingredients_dict에 정의되어 있지 않습니다.")

    # 3. 파일 저장
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write("-- [1] Ingredient Master\n" + "\n".join(ingredient_inserts) + "\n\n")
        f.write("-- [2] Recipes\n" + "\n".join(recipe_inserts) + "\n\n")
        f.write("-- [3] Recipe Ingredient Mappings (Alias-Normalized)\n" + "\n".join(mapping_inserts))

    print(f"✅ 별칭 변환 로직 반영 완료: {save_path}")

if __name__ == "__main__":
    generate_final_erd_sql()