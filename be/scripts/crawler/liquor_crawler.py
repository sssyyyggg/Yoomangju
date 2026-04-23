import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import os

def crawl_literature_tailored():
    url = "http://koreansool.kr/ktw/php/print_table.php?table=book"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = 'utf-8'
        soup = BeautifulSoup(response.text, 'html.parser')

        all_rows = soup.find_all('tr')
        data_list = []

        for row in all_rows:
            cols = row.find_all(['td', 'th'])

            # 칸이 2개 이상인 줄만 공략 (첫 칸은 빈칸, 두 번째 칸에 모든 데이터가 몰려있음)
            if len(cols) >= 2:
                # 두 번째 칸의 전체 텍스트를 가져옵니다.
                raw_text = cols[1].text.strip()

                # 텍스트를 탭(\t)을 기준으로 조각냅니다.
                parts = raw_text.split('\t')

                # 정상적으로 3조각(서명/저자/비고)이 난 경우만 데이터로 취급
                if len(parts) >= 3:
                    # 1. 서명 추출: '산가요록(山家要錄), 원본, 참조' -> 쉼표 앞부분만 가져옴
                    title = parts[0].split(',')[0].strip()

                    # 2. 저자 및 연도 분리: '전순의(全循義) 1450년'
                    author_year = parts[1].strip()

                    # 연도(숫자)만 뽑아내기
                    year_match = re.search(r'\d+', author_year)
                    write_at = int(year_match.group()) if year_match else 0

                    # 💡 수정된 부분: 첫 번째 숫자를 기준으로 쪼갠 뒤 맨 앞조각(저자)만 가져옵니다!
                    # 예: "저자미상 1800대 후반" -> ["저자미상 ", "800대 후반"] -> "저자미상"
                    author = re.split(r'\d', author_year)[0].strip()

                    # 3. 비고 추출
                    memo = parts[2].strip()

                    # SQL 에러 방지용 따옴표 탈출 처리
                    title_sql = title.replace("'", "''")
                    author_sql = author.replace("'", "''")
                    memo_sql = memo.replace("'", "''")

                    data_list.append([title_sql, author_sql, write_at, memo_sql])

        if not data_list:
            print("⚠️ 파싱된 데이터가 없습니다.")
            return

        # 데이터 프레임 변환
        df = pd.DataFrame(data_list, columns=['title', 'author', 'write_at', 'memo'])

        # 파일 저장 경로 설정
        current_dir = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(current_dir, 'literature_final.csv')
        sql_path = os.path.join(current_dir, 'insert_literature_final.sql')

        # 1. CSV 저장 (확인용)
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')

        # 2. SQL 저장 (DB 삽입용)
        with open(sql_path, 'w', encoding='utf-8') as f:
            f.write("-- 전통주 문헌 데이터 (맞춤형 파싱 완료)\n\n")
            for _, row in df.iterrows():
                sql = (f"INSERT INTO literature (title, author, write_at, memo) "
                       f"VALUES ('{row['title']}', '{row['author']}', {row['write_at']}, '{row['memo']}');\n")
                f.write(sql)

        print(f"✅ 축하합니다! 총 {len(df)}건의 데이터를 완벽하게 해체했습니다.")
        print(f"📁 CSV 파일: {csv_path}")
        print(f"📁 SQL 파일: {sql_path}")

    except Exception as e:
        import traceback
        print(f"❌ 오류 발생:\n{traceback.format_exc()}")

if __name__ == "__main__":
    crawl_literature_tailored()