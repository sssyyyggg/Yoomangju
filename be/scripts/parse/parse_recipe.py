import json
import os
import re

def generate_final_erd_sql():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    ingredients_path = os.path.join(current_dir, 'ingredients_dict.json')
    final_db_path = os.path.join(current_dir, 'final_DB.json')
    lit_sql_path = os.path.join(current_dir, 'insert_literature_final.sql')
    save_path = os.path.join(current_dir, 'insert_master_data_final.sql')

    # ---------------------------------------------------------
    # [0] 문헌(Literature) SQL 파싱 및 ID 강제 주입
    # ---------------------------------------------------------
    literature_map = {}
    lit_inserts = []

    if os.path.exists(lit_sql_path):
        with open(lit_sql_path, 'r', encoding='utf-8') as f:
            # 한 줄씩 읽지 않고, 파일 전체를 통째로 읽어옵니다.
            content = f.read()

        # "INSERT INTO literature"를 기준으로 덩어리째 쪼개서 멀티라인 문제를 회피합니다.
        statements = content.split("INSERT INTO literature")
        lit_id = 1

        for stmt in statements:
            if not stmt.strip():
                continue

            # 🌟 핵심 해결책: memo 안의 줄바꿈(\n) 때문에 따옴표가 끊기는 현상 방지!
            # 줄바꿈을 띄어쓰기(공백) 한 칸으로 치환하여 안전한 한 줄짜리 쿼리로 만듭니다.
            clean_stmt = stmt.replace('\n', ' ')

            # 잘라냈던 INSERT 구문을 다시 붙여서 완전한 쿼리로 복구
            full_stmt = "INSERT INTO literature " + clean_stmt.strip()

            # 정규식으로 title 추출
            match = re.search(r"VALUES\s*\(\s*'([^']+)'", full_stmt)
            if match:
                full_title = match.group(1)
                clean_title = re.sub(r'\(.*?\)', '', full_title).strip()
                literature_map[full_title] = lit_id
                literature_map[clean_title] = lit_id

                # literature_id를 쿼리문 안에 안전하게 주입
                new_line = re.sub(r"INSERT INTO literature\s*\((.*?)\)\s*VALUES\s*\(",
                                  f"INSERT INTO literature (literature_id, \\1) VALUES ({lit_id}, ", full_stmt)
                lit_inserts.append(new_line.strip())
                lit_id += 1
    else:
        print("⚠️ insert_literature_final.sql 파일이 없어 문헌 데이터를 건너뜁니다.")

    # ---------------------------------------------------------
    # [1] 재료(Ingredients) 사전 파싱
    # ---------------------------------------------------------
    with open(ingredients_path, 'r', encoding='utf-8') as f:
        ingredients_data = json.load(f)

    ingredient_map = {}
    ingredient_inserts = []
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

    # ---------------------------------------------------------
    # [2] 레시피 및 매핑 데이터 파싱 (Recipes, Source, Mappings)
    # ---------------------------------------------------------
    with open(final_db_path, 'r', encoding='utf-8') as f:
        recipes_data = json.load(f)

    recipe_inserts = []
    mapping_inserts = []
    source_inserts = []
    mapping_id_counter = 1

    for r_idx, recipe in enumerate(recipes_data, 1):
        mapping_key = recipe.get('recipe_id', '')
        title = recipe.get('title', '').replace("'", "''")

        era = recipe.get('era', '')
        country = recipe.get('country', '')
        region = recipe.get('region', '')

        facets = recipe.get('search_meta', {}).get('facets', {})
        category_type = facets.get('category_type', '')
        category_grain = facets.get('category_grain', '')
        category_mash = facets.get('category_mash', '')

        # =========================================================
        # 🌟 철벽 방어: Season 추출 로직 (JSON 모든 깊이 탐색)
        # =========================================================
        raw_season = recipe.get('season')
        if not raw_season:
            raw_season = recipe.get('search_meta', {}).get('season')
        if not raw_season:
            raw_season = recipe.get('search_meta', {}).get('facets', {}).get('season')
        if not raw_season:
            raw_season = recipe.get('detail_meta', {}).get('season')

        # 리스트일 경우 ["봄", "가을"] -> "봄, 가을" 로 변환
        if isinstance(raw_season, list):
            valid_seasons = [str(s).strip().replace("'", "''") for s in raw_season if str(s).strip()]
            season_str = ", ".join(valid_seasons)
        elif isinstance(raw_season, str):
            season_str = raw_season.strip().replace("'", "''")
        else:
            season_str = ""

        # 값이 있으면 작은따옴표로 감싸고, 없으면 완벽한 SQL NULL로 처리
        final_season = f"'{season_str}'" if season_str else "NULL"
        # =========================================================

        recipe_inserts.append(
            f"INSERT INTO recipes (recipe_id, mapping_key, title, category_type, category_grain, category_mash, season, era, country, region) "
            f"VALUES ({r_idx}, '{mapping_key}', '{title}', '{category_type}', '{category_grain}', '{category_mash}', {final_season}, '{era}', '{country}', '{region}');"
        )

        # 문헌(Source) 매핑
        raw_source = recipe.get('source', '')
        if not raw_source:
            raw_source = recipe.get('detail_meta', {}).get('original_source', '')

        sources_to_check = []
        if isinstance(raw_source, list):
            sources_to_check = raw_source
        elif raw_source:
            sources_to_check = [s.strip() for s in str(raw_source).split(",")]

        for s_val in sources_to_check:
            if not s_val: continue

            clean_s_val = re.sub(r'\(.*?\)', '', str(s_val)).strip()
            matched_lit_id = literature_map.get(clean_s_val) or literature_map.get(str(s_val))

            if not matched_lit_id:
                for key, l_id in literature_map.items():
                    if clean_s_val in key or key in clean_s_val:
                        matched_lit_id = l_id
                        break

            if matched_lit_id:
                mapping_str = f"INSERT INTO source (literature_id, recipe_id) VALUES ({matched_lit_id}, {r_idx});"
                if mapping_str not in source_inserts:
                    source_inserts.append(mapping_str)

        # [3] 재료(Process) 용량 합산
        aggregated_ingredients = {}
        flat_list = recipe.get('search_meta', {}).get('ingredients_flat', [])

        for flat_name in flat_list:
            if not flat_name: continue
            if flat_name not in ingredient_map:
                last_ing_id += 1
                ingredient_map[flat_name] = last_ing_id
                safe_name = flat_name.replace("'", "''")
                ingredient_inserts.append(f"INSERT INTO ingredients (ingredient_id, name) VALUES ({last_ing_id}, '{safe_name}');")

            ing_id = ingredient_map[flat_name]
            aggregated_ingredients[ing_id] = {'amount': 0.0, 'unit': ''}

        for step in recipe.get('process', []):
            for ing in step.get('ingredients', []):
                ing_name = ing.get('name', '')
                if not ing_name: continue

                if ing_name not in ingredient_map:
                    last_ing_id += 1
                    ingredient_map[ing_name] = last_ing_id
                    safe_ing_name = ing_name.replace("'", "''")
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

        for ing_id, data in aggregated_ingredients.items():
            final_amount = "NULL" if data['amount'] == 0 else (int(data['amount']) if data['amount'].is_integer() else data['amount'])
            final_unit = f"'{data['unit']}'" if data['unit'] else "NULL"

            mapping_inserts.append(
                f"INSERT INTO recipe_ingredients (recipe_ingredients_id, recipe_id, ingredient_id, amount, unit) "
                f"VALUES ({mapping_id_counter}, {r_idx}, {ing_id}, {final_amount}, {final_unit});"
            )
            mapping_id_counter += 1

    # ---------------------------------------------------------
    # [4] 결과 저장
    # ---------------------------------------------------------
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write("-- [1] Ingredients (Master + Auto-registered)\n" + "\n".join(ingredient_inserts) + "\n\n")
        f.write("-- [2] Recipes\n" + "\n".join(recipe_inserts) + "\n\n")
        f.write("-- [3] Recipe-Ingredient Mappings\n" + "\n".join(mapping_inserts) + "\n\n")
        f.write("-- [4] Literature-Recipe Mappings (source)\n" + "\n".join(source_inserts))

    print(f"✅ 완료! Season 속성이 '봄, 가을' 형태로 정확히 변환되어 저장되었습니다.")

if __name__ == "__main__":
    generate_final_erd_sql()
