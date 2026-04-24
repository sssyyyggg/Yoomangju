import json
import os

def generate_final_erd_sql():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    ingredients_path = os.path.join(current_dir, 'ingredients_dict.json')
    final_db_path = os.path.join(current_dir, 'final_DB.json')
    save_path = os.path.join(current_dir, 'insert_master_data_final.sql')

    # 1. 기존 재료 사전 로드
    with open(ingredients_path, 'r', encoding='utf-8') as f:
        ingredients_data = json.load(f)

    ingredient_map = {}
    ingredient_inserts = []
    # 마지막 ID 기억 (새로운 재료 추가를 위함)
    last_ing_id = 0

    for idx, item in enumerate(ingredients_data, 1):
        main_name = item.get('name')
        aliases = item.get('aliases', [])
        if main_name:
            ingredient_map[main_name] = idx
            last_ing_id = idx
            if isinstance(aliases, list):
                for alias in aliases:
                    if alias: ingredient_map[alias] = idx
            safe_name = str(main_name).replace("'", "''")
            ingredient_inserts.append(f"INSERT INTO ingredients (ingredient_id, name) VALUES ({idx}, '{safe_name}');")

    # 2. 레시피 파싱 및 자동 등록
    with open(final_db_path, 'r', encoding='utf-8') as f:
        recipes_data = json.load(f)

    recipe_inserts = []
    mapping_inserts = []
    mapping_id_counter = 1

    for r_idx, recipe in enumerate(recipes_data, 1):
        mapping_key = recipe.get('recipe_id', '')
        title = recipe.get('title', '').replace("'", "''")

        # 레시피 기본 정보 파싱 (생략 가능 로직들)
        era, country, region = recipe.get('era', ''), recipe.get('country', ''), recipe.get('region', '')
        facets = recipe.get('search_meta', {}).get('facets', {})
        category_type = facets.get('category_type', '')
        category_grain = facets.get('category_grain', '')
        category_mash = facets.get('category_mash', '')
        raw_season = recipe.get('season', '')
        season = ",".join(raw_season) if isinstance(raw_season, list) else (raw_season or '')

        recipe_inserts.append(
            f"INSERT INTO recipes (recipe_id, mapping_key, title, category_type, category_grain, category_mash, season, era, country, region) "
            f"VALUES ({r_idx}, '{mapping_key}', '{title}', '{category_type}', '{category_grain}', '{category_mash}', '{season}', '{era}', '{country}', '{region}');"
        )

        aggregated_ingredients = {}

        # 🌟 핵심: ingredients_flat을 1순위로 순회 (자동 등록 로직) 🌟
        flat_list = recipe.get('search_meta', {}).get('ingredients_flat', [])
        for flat_name in flat_list:
            if not flat_name: continue

            # 사전에 없는 재료(예: 고슴도치 껍질) 자동 등록
            if flat_name not in ingredient_map:
                last_ing_id += 1
                ingredient_map[flat_name] = last_ing_id
                safe_name = flat_name.replace("'", "''")
                ingredient_inserts.append(f"INSERT INTO ingredients (ingredient_id, name) VALUES ({last_ing_id}, '{safe_name}');")
                print(f"✨ 신규 재료 자동 등록: '{flat_name}' (ID: {last_ing_id})")

            ing_id = ingredient_map[flat_name]
            aggregated_ingredients[ing_id] = {'amount': 0.0, 'unit': ''}

        # 3. process 데이터를 통한 용량 합산
        for step in recipe.get('process', []):
            for ing in step.get('ingredients', []):
                ing_name = ing.get('name', '')
                if not ing_name: continue

                # 상세 과정에만 있는 재료도 자동 등록
                if ing_name not in ingredient_map:
                    last_ing_id += 1
                    ingredient_map[ing_name] = last_ing_id
                    # 1. f-string 밖에서 미리 안전한 이름으로 변환 (백슬래시 불필요)
                    safe_ing_name = ing_name.replace("'", "''")

                    # 2. 변환된 변수를 f-string에 쏙 집어넣기
                    ingredient_inserts.append(f"INSERT INTO ingredients (ingredient_id, name) VALUES ({last_ing_id}, '{safe_ing_name}');")

                ing_id = ingredient_map[ing_name]
                try:
                    amount = float(ing.get('amount', 0))
                except:
                    amount = 0.0

                unit = ing.get('unit', '')
                if ing_id in aggregated_ingredients:
                    aggregated_ingredients[ing_id]['amount'] += amount
                    if not aggregated_ingredients[ing_id]['unit']: aggregated_ingredients[ing_id]['unit'] = unit
                else:
                    aggregated_ingredients[ing_id] = {'amount': amount, 'unit': unit}

        # 4. 최종 매핑 SQL 생성
        for ing_id, data in aggregated_ingredients.items():
            final_amount = "NULL" if data['amount'] == 0 else (int(data['amount']) if data['amount'].is_integer() else data['amount'])
            final_unit = f"'{data['unit']}'" if data['unit'] else "NULL"

            mapping_inserts.append(
                f"INSERT INTO recipe_ingredients (recipe_ingredients_id, recipe_id, ingredient_id, amount, unit) "
                f"VALUES ({mapping_id_counter}, {r_idx}, {ing_id}, {final_amount}, {final_unit});"
            )
            mapping_id_counter += 1

    # 결과 저장
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write("-- [1] Ingredients (Master + Auto-registered)\n" + "\n".join(ingredient_inserts) + "\n\n")
        f.write("-- [2] Recipes\n" + "\n".join(recipe_inserts) + "\n\n")
        f.write("-- [3] Mappings\n" + "\n".join(mapping_inserts))

    print(f"✅ 완료! 자동 등록된 재료 포함 전체 매핑이 반영되었습니다.")

if __name__ == "__main__":
    generate_final_erd_sql()