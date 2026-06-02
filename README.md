# D2C Agentic AI Brain

D2C 판매/마케팅 성과 분석, 경쟁사 프로모션 대응, 시나리오 손익 시뮬레이션, 보고서 자동화를 수행하는 AI Agent MVP입니다.

## 핵심 기능

1. 자연어 질문/요청 입력
2. RAG 기반 내부 지식 검색
3. 멀티 Agent 분석/검증
4. 인사이트 및 액션 아이템 제안
5. Word/PPT 보고서 자동 생성
6. 에이전트 수행 업무를 그래프 메모리에 저장
7. 동일/유사 업무 흐름의 노드/링크 weight를 강화하여 다음 작업에 재사용
8. Streamlit 대시보드 기반 통합 경험

## 아키텍처

```text
User Question
   ↓
Task Decomposer
   ↓
Search Agent ─ RAG
   ↓
Analysis Agent ─ D2C KPI / Root Cause
   ↓
Scenario Agent ─ Promotion / Profit Simulation
   ↓
Validation Agent ─ Evidence / Confidence Check
   ↓
Insight Agent ─ Final Action Proposal
   ↓
Graph Memory Reinforcement ─ SQLite + NetworkX GEXF
   ↓
Report Generator ─ Word / PPT
```

## 폴더 구조

```text
app.py                         # Streamlit 앱
run_cli.py                     # VS Code/터미널 실행용 CLI
requirements.txt
.env.example
.streamlit/secrets.toml.example
data/
  sample_d2c_sales.csv
  competitor_promos.csv
  knowledge_base.md
src/
  agents.py                    # 검색/분석/시나리오/검증/인사이트 Agent
  graph_memory.py              # 노드/링크 강화 메모리
  llm.py                       # HF Router/OpenAI-compatible 호출 + Mock fallback
  orchestrator.py              # 멀티 Agent 오케스트레이션
  rag.py                       # Local TF-IDF RAG
  report_generator.py          # Word/PPT 생성
tests/test_smoke.py
scripts/validate.py
```

## VS Code 로컬 실행

```bash
cd d2c_agentic_ai
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

`.env`에 Hugging Face 토큰을 넣으면 실제 LLM 호출이 활성화됩니다. 토큰이 없으면 Mock LLM으로 전체 파이프라인을 검증할 수 있습니다.

```env
LLM_PROVIDER=hf_router
HF_TOKEN=hf_xxxxxxxxxxxxxxxxx
HF_MODEL_ID=google/gemma-4-26B-A4B-it
HF_ROUTER_URL=https://router.huggingface.co/v1/chat/completions
APP_MODE=demo
```

CLI 실행:

```bash
python run_cli.py "최근 D2C 매출 하락 원인을 분석하고 다음 주 프로모션 액션을 제안해줘" --report
```

검증:

```bash
python scripts/validate.py
pytest -q
```

## Streamlit 실행

```bash
streamlit run app.py
```

브라우저에서 CSV 업로드, 자연어 질문, 에이전트 실행, Word/PPT/GEXF 다운로드를 확인할 수 있습니다.

## Streamlit Cloud 배포

1. GitHub에 이 폴더를 업로드합니다.
2. Streamlit Community Cloud에서 새 앱을 생성합니다.
3. Main file path를 `app.py`로 설정합니다.
4. App settings > Secrets에 아래 형식으로 저장합니다.

```toml
LLM_PROVIDER = "hf_router"
HF_TOKEN = "hf_xxxxxxxxxxxxxxxxx"
HF_MODEL_ID = "google/gemma-4-26B-A4B-it"
HF_ROUTER_URL = "https://router.huggingface.co/v1/chat/completions"
APP_MODE = "demo"
```

## 그래프 메모리 강화 방식

에이전트가 작업을 완료하면 실제 업무 Activity가 노드로 저장됩니다.

예시:

```text
RAG 데이터검색 → D2C KPI 분석 → 프로모션 시나리오 → 분석 검증 → 인사이트/액션 제안
```

동일한 순서가 반복 성공하면 링크 weight가 증가합니다. 다른 업무가 다음과 같이 수행되면:

```text
RAG 데이터검색 → D2C KPI 분석 → 경쟁사 가격 예측 → 분석 검증
```

공통 prefix인 `RAG 데이터검색 → D2C KPI 분석` 링크가 강화됩니다. 이후 신규 에이전트 작업이 `RAG 데이터검색`으로 시작되면 `D2C KPI 분석`이 추천 경로로 올라옵니다.

## 운영 확장 포인트

- RAG: 현재 TF-IDF 로컬 RAG → Chroma, Qdrant, Weaviate, OpenSearch Vector로 교체
- 데이터: CSV → BigQuery, Snowflake, Databricks, PostgreSQL 연동
- Tableau: Tableau REST API/Embedding API를 통해 대시보드 context 전달
- KNOX Teams/메신저: Webhook adapter 추가
- LLMOps: trace 저장, prompt versioning, evaluation dataset, human feedback loop 추가
- 강화학습: 현재 graph weight 기반 reinforcement → reward model/trajectory optimization으로 확장
