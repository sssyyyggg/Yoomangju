// ─────────────────────────────────────────────────────────────────────────────
// 레시피 관련 타입 정의
// 추후 백엔드 API 연동 시 이 타입을 기준으로 응답 데이터를 매핑합니다.
// ─────────────────────────────────────────────────────────────────────────────

export interface RecipeIngredient {
  name: string;
  amount: number;
  unit: string;
  form?: string;
}

export interface RecipeStep {
  step_no: number;
  stage: string;
  actions: string[];
  ingredients: RecipeIngredient[];
  day_no?: number;
}

export interface RecipeFacets {
  category_type: string;   // 주종 (발효주, 증류주, 과하주, 혼성주)
  category_grain: string;  // 제조 방식/원료 (순곡주, 약용주, 중탕주)
  category_mash: string;   // 담금 방식 (단양주, 이양주, 삼양주, ...)
  speed: string;           // 제조 속도 (빠름, 보통, 느림)
}

export interface RecipeSearchMeta {
  categories: string[];
  facets: RecipeFacets;
  ingredient_names: string[];
  speed: string;
}

export interface Recipe {
  recipe_id: string;
  title: string;
  literatureTitles: string[];
  era: string | null;
  country: string | null;
  raw_text: {
    trs_text: string;
    index_text: string;
  };
  ingredient_ids: { $oid: string }[];
  search_meta: RecipeSearchMeta;
  process: RecipeStep[];
  detail_meta: {
    original_title: string;
    original_source: string;
  };
  ai_meta: {
    ingredients_generated: boolean;
    process_generated: boolean;
    last_pipeline_run: string;
  };
  // 추후 추가 예정 필드
  season?: '봄' | '여름' | '가을' | '겨울';
}

// ─────────────────────────────────────────────
// 필터 관련 타입
// 추후 백엔드 query parameter와 1:1 매핑됩니다.
// ─────────────────────────────────────────────
export interface RecipeFilters {
  season: string[];          // ['봄', '여름']
  category_type: string[];   // ['발효주', '증류주']
  category_grain: string[];  // ['순곡주']
  category_mash: string[];   // ['이양주']
  source_name: string;       // 표시용 이름
  literatureId?: number;     // 서버 전송용 ID
}

export const FILTER_ALL = '전체';

export const FILTER_OPTIONS = {
  season: ['전체', '봄', '여름', '가을', '겨울'],
  category_type: ['전체', '발효주', '증류주', '과하주', '혼성주'],
  category_grain: ['전체', '순곡주', '약용주', '중탕주'],
  category_mash: ['전체', '단양주', '이양주', '삼양주', '사양주', '오양주', '칠양주'],
} as const;

export const FILTER_KEYS = (Object.keys(FILTER_OPTIONS) as Array<keyof typeof FILTER_OPTIONS>);

export const FILTER_LABELS: Record<keyof RecipeFilters, string> = {
  season: '계절',
  category_type: '주종',
  category_grain: '제조 방식',
  category_mash: '담금 방식',
  source_name: '문헌 출처',
  literatureId: '문헌 ID',
};

// ─────────────────────────────────────────────
// 104개 고대문헌 출처 목록
// 추후 GET /api/recipes/sources 로 동적으로 교체 예정
// ─────────────────────────────────────────────
export const SOURCE_NAMES: string[] = [
  '가정일용보감', '각방별양', '감저종식법', '계미서', '고사신서',
  '고사십이집', '구황보유방', '군학회등', '군학회등신선고', '규곤요람',
  '규합총서', '김승지댁주방문', '농정회요', '동의보감', '동춘당음식법',
  '리생원책보주방문', '리생원책보주방', '5리생원책보주방문', '민천집설', '보감록',
  '보덕공비망록', '봉접요람', '부인필지', '사시찬요초', '사전사례편고',
  '산가요록', '산가요록과', '산림경제', '색경', '성호사설',
  '속고사촬요', '속편고사촬요', '수세비결', '수운잡방', '술만드는법',
  '술방문', '술빚는법', '승부리안주방문', '시의전서', '시헌서1885',
  '양조법서', '양주방', '양주방법', '양주법', '양주집감',
  '양주집', '양주집서', '언문후생록', '여범', '역주방문',
  '오주연문장전산고', '온주법', '요록', '우음제방', '유성룡비망기',
  '윤씨음식법', '음식디미방', '음식방문', '음식방문니라', '음식보',
  '음식절조', '음식책사', '음식책', '음식책팔', '의방합편',
  '의휘', '이씨음식법', '인동장씨', '임원경제지', '잡초',
  '정일당잡지', '조선요리제법', '조선무쌍신식요리제법', '조씨배명력', '주방',
  '주방문', '주방문초', '주식방문', '주식시의', '주정',
  '주찬', '주찬방', '주촌신방', '증보산림경제', '지지당유고',
  '치생요람', '태상지', '태상향의도병', '하생원주방문', '향약집성방',
  '해동농서', '현풍곽씨언간', '홍씨주방문', '활인심방', '후생록',
    '조선음식만드는법', '주방(이씨소장본)', '주방문조과법',
    '주식방문(국립중앙도서관)', '주식방문(노가재본)',
  ];

// ─────────────────────────────────────────────
// API 응답 타입 (스웨거 기준)
// ─────────────────────────────────────────────

export interface RecipeListItem {
  recipeId: number;
  mappingKey: string;
  title: string;
  categoryType: string;
  categoryGrain: string;
  categoryMash: string;
  season: string;
  literatureTitles: Literature[];
}

export interface RecipeListResponse {
  status: number;
  message: string;
  data: RecipeListItem[];
}

// ─────────────────────────────────────────────
// 레시피 검색 관련 타입 (스웨거 기준)
// ─────────────────────────────────────────────

export interface RecipeSearchCondition {
  keyword?: string;
  categoryType?: string | string[];
  categoryGrain?: string | string[];
  categoryMash?: string | string[];
  season?: string | string[]; // 계절 필터 추가
  literatureId?: number;        // 문헌 필터 추가 (ID 기반)
  era?: string;
  country?: string;
  region?: string;
}

export interface Pageable {
  page?: number;
  size?: number;
  sort?: string[];
}

export interface RecipeSearchResponse {
  status: number;
  message: string;
  data: {
    data: RecipeListItem[];
    meta: {
      totalElements: number;
      totalPages: number;
      currentPage: number;
      size: number;
    };
  };
}

/** 레시피 상세 정보 */
export interface RecipeDetail {
  recipeId: number;
  mappingKey: string;
  title: string;
  categoryType: string;
  categoryGrain: string;
  categoryMash: string;
  season: string;
  era: string;
  country: string;
  region: string;
  literatures: Literature[];
  trsText: string; // 번역 텍스트
  speed: string;   // 속도/기간 정보
  ingredients: Ingredient[];
  processes?: ProcessStep[];
}

export interface Ingredient {
  name: string;
  amount: number | null;
  unit: string | null;
  note: string | null;
}

export interface ProcessStep {
  step: number;
  content: string;
  imageUrl: string | null;
}

/** 레시피 상세 조회 응답 */
export interface RecipeDetailResponse {
  status: number;
  message: string;
  data: RecipeDetail;
}

/** 문헌 정보 */
export interface Literature {
  id: number;
  title: string;
  author?: string;
  writeAt?: number;
  memo?: string;
}

/** 전체 문헌 목록 조회 응답 */
export interface LiteratureListResponse {
  status: number;
  message: string;
  data: Literature[];
}

/** 레시피 군집 정보 */
export interface RecipeClusterItem {
  recipe_id: string;
  title: string;
  score: number;
  matched_items: string[];
  missing_items: string[];
}

/** 레시피 군집 조회 응답 */
export interface RecipeClusterResponse {
  status: number;
  message: string;
  data: {
    result: RecipeClusterItem[];
  };
}
