---

# 🍶 Yoomang (유망): AI 기반 전통주 레시피 플랫폼

> "전통의 향을 현대의 기술로 빚다"  
> Yoomang은 AI 기술을 활용하여 잊혀져 가는 전통주 레시피를 복원하고, 사용자가 자신만의 술을 빚을 수 있도록 돕는 스마트 전통주 비서 서비스입니다.

---

## 🚀 서비스 개요
전통주에 대한 진입장벽을 낮추기 위해 AI 챗봇을 통한 레시피 추천 및 질의응답, 가상 환경에서의 양조 시뮬레이션, 그리고 나만의 양조 기록을 남길 수 있는 서비스를 제공합니다.

---

## ✨ 주요 기능

1. 🤖 AI 전통주 챗봇 (Nuruk Chat)
- RAG(Retrieval-Augmented Generation) 기반 답변: 방대한 전통주 문헌 데이터를 바탕으로 정확한 레시피와 정보를 제공합니다.
- 의도 파악 및 라우팅: 단순 인사부터 복합적인 레시피 질문까지 사용자의 의도를 분석하여 최적화된 답변을 생성합니다.
- 맞춤형 추천: 사용자의 취향이나 보유 재료에 맞는 전통주를 추천합니다.

2. 🧪 양조 시뮬레이션
- 가상 양조 체험: 실제 술을 빚기 전, 재료와 환경 변수를 설정하여 양조 과정을 시뮬레이션합니다.
- 결과 예측: 선택한 레시피와 환경에 따른 도수, 당도 등의 결과를 미리 확인하여 실패율을 줄입니다.

3. 📝 양조 일지 (Brewing Journal)
- 기록 관리: 실제 양조 과정의 온도, 습도, 변화 양상을 날짜별로 기록하고 관리합니다.
- 성장 히스토리: 과거 기록을 복기하며 나만의 최적화된 레시피를 완성해 나갈 수 있습니다.

4. 🔍 레시피 조회 및 유사 술 찾기
- 방대한 DB: 고문헌부터 현대 레시피까지 아우르는 전통주 데이터베이스를 제공합니다.
- 데이터 기반 군집화(Clustering): 선호하는 술과 성분이 유사하거나 맛의 특징이 비슷한 다른 전통주를 추천합니다.

---

## 🛠 기술 스택

Frontend
- Framework: React 18, TypeScript, Vite
- State Management: Zustand, TanStack Query (v5)
- Styling: Tailwind CSS, Shadcn UI
- Build Tool: Vite

Backend
- Framework: Java 17, Spring Boot 3.5.x
- Database: MySQL (RDB), MongoDB (NoSQL)
- Cache & Session: Redis
- Security: Spring Security, JWT (JSON Web Token)
- Documentation: Springdoc OpenAPI (Swagger)

AI Service
- Framework: Python, FastAPI
- LLM & Orchestration: LangChain, OpenAI GPT, Anthropic Claude
- Vector Search: FAISS (Facebook AI Similarity Search)
- Data Processing: Pandas, NumPy, Beautiful Soup 4

Infrastructure & DevOps
- Containerization: Docker, Docker Compose
- CI/CD: Jenkins
- Web Server: Nginx

---

## 🏗 시스템 아키텍처

```mermaid
graph TD
    User((사용자)) <--> FE[React Frontend]
    FE <--> BE[Spring Boot Backend]
    BE <--> AI[FastAPI AI Server]
    
    subgraph Storage
        BE --- MySQL[(MySQL)]
        BE --- Redis[(Redis)]
        AI --- MongoDB[(MongoDB)]
        AI --- FAISS[(FAISS Index)]
    end

```

---

## 📂 프로젝트 구조

```text
.
├── ai/                # FastAPI 기반 AI 로직 및 RAG 파이프라인
├── be/                # Spring Boot 기반 비즈니스 로직 및 API 서버
├── fe/                # React 기반 프론트엔드 웹 서비스
├── data/              # 원천 데이터 및 전처리 스크립트
├── docker-compose.yml # 전체 서비스 컨테이너 설정
└── Jenkinsfile        # CI/CD 파이프라인 설정

```

---

## ⚙️ 시작하기

환경 변수 설정
각 디렉토리(ai/, be/, fe/)의 .env 또는 application.yaml 파일을 설정해야 합니다.

* API Keys: OpenAI, Anthropic
* DB Info: MySQL, MongoDB, Redis 설정

실행 방법

```bash
# 전체 프로젝트 실행
docker-compose up -d --build

```

---

## 👥 팀 정보 (Yoomang)

* SSAFY 14기 프로젝트
* Group: com.ssafy.yoomang

---

## 💡 기대 효과

* 전통의 계승: 잊혀져 가는 고문헌 레시피를 디지털화하여 누구나 쉽게 접근 가능
* 양조 진입장벽 완화: 시뮬레이션과 AI 가이드를 통해 초보자도 쉽게 술 빚기 도전
* 데이터 중심 양조: 감에 의존하던 전통 방식을 데이터 기반으로 체계화

---

```