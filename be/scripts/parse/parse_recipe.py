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

    ingredient_map = {}
    ingredient_inserts = []

    for idx, item in enumerate(ingredients_data, 1):
        main_name = item.get('name')
        aliases = item.get('aliases', [])

        if main_name:
            ingredient_map[main_name] = idx

            # 별칭들도 모두 동일한 ID로 매핑
            if isinstance(aliases, list):
                for alias in aliases:
                    if alias:
                        ingredient_map[alias] = idx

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

        # 🌟 Recipe_Ingredients 매핑 (용량 합산 로직) 🌟
        # 레시피별로 재료를 합산하기 위한 딕셔너리
        aggregated_ingredients = {}

        # process 내부를 순회하며 재료 용량을 합산합니다.
        for step in recipe.get('process', []):
            for ing in step.get('ingredients', []):
                ing_name = ing.get('name', '')
                ing_id = ingredient_map.get(ing_name)

                # amount 값이 없을 경우 0 처리, 문자열일 경우 숫자(float)로 변환
                try:
                    amount = float(ing.get('amount', 0))
                except ValueError:
                    amount = 0.0

                unit = ing.get('unit', '')

                if ing_id:
                    if ing_id in aggregated_ingredients:
                        # 이미 등록된 재료라면 용량만 더합니다! (예: 밑술 물 36000 + 덧술 물 54000)
                        aggregated_ingredients[ing_id]['amount'] += amount
                    else:
                        # 처음 나온 재료라면 딕셔너리에 초기화합니다.
                        aggregated_ingredients[ing_id] = {'amount': amount, 'unit': unit}
                else:
                    print(f"⚠️ 매핑 누락: '{ing_name}' 재료가 ingredients_dict에 정의되어 있지 않습니다.")

        # 합산이 끝난 딕셔너리를 바탕으로 INSERT 쿼리를 생성합니다.
        for ing_id, data in aggregated_ingredients.items():
            # 소수점이 없는 숫자(예: 15000.0)는 정수(15000)로 깔끔하게 표현
            final_amount = int(data['amount']) if data['amount'].is_integer() else data['amount']
            final_unit = data['unit']

            mapping_sql = (
                f"INSERT INTO recipe_ingredients (recipe_ingredients_id, recipe_id, ingredient_id, amount, unit) "
                f"VALUES ({mapping_id_counter}, {r_idx}, {ing_id}, {final_amount}, '{final_unit}');"
            )
            mapping_inserts.append(mapping_sql)
            mapping_id_counter += 1

    # 3. 파일 저장
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write("-- [1] Ingredient Master\n" + "\n".join(ingredient_inserts) + "\n\n")
        f.write("-- [2] Recipes\n" + "\n".join(recipe_inserts) + "\n\n")
        f.write("-- [3] Recipe Ingredient Mappings (Amount Summed)\n" + "\n".join(mapping_inserts))

    print(f"✅ 재료 용량(amount) 합산 및 매핑 반영 완료: {save_path}")

if __name__ == "__main__":
    generate_final_erd_sql()