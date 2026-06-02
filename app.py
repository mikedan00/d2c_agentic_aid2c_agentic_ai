from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import DATA_DIR, RUNTIME_DIR, settings
from src.graph_memory import GraphMemory
from src.orchestrator import D2CAgentOrchestrator
from src.report_generator import generate_ppt_report, generate_word_report

st.set_page_config(page_title="D2C Agentic AI", layout="wide")
st.title("🧠 D2C Agentic AI Brain")
st.caption("RAG + Multi-Agent + Graph Memory Reinforcement + Report Automation")

with st.sidebar:
    st.header("LLM 설정")
    st.write(f"Provider: `{settings.llm_provider}`")
    st.write(f"Model: `{settings.hf_model_id}`")
    st.info("HF_TOKEN이 없으면 데모 Mock LLM으로 동작합니다.")
    uploaded_sales = st.file_uploader("D2C Sales CSV", type=["csv"])
    uploaded_comp = st.file_uploader("Competitor Promo CSV", type=["csv"])

sales_path = DATA_DIR / "sample_d2c_sales.csv"
comp_path = DATA_DIR / "competitor_promos.csv"
if uploaded_sales:
    sales_path = RUNTIME_DIR / "uploaded_sales.csv"
    sales_path.write_bytes(uploaded_sales.getvalue())
if uploaded_comp:
    comp_path = RUNTIME_DIR / "uploaded_competitors.csv"
    comp_path.write_bytes(uploaded_comp.getvalue())

sales = pd.read_csv(sales_path)
col1, col2, col3, col4 = st.columns(4)
col1.metric("Revenue", f"{sales['revenue'].sum():,.0f}원")
col2.metric("Orders", f"{sales['orders'].sum():,.0f}")
col3.metric("CVR", f"{sales['orders'].sum()/sales['visits'].sum():.2%}")
col4.metric("ROAS", f"{sales['revenue'].sum()/sales['ad_spend'].sum():.2f}")

st.subheader("성과 데이터")
chart_df = sales.copy()
chart_df["date"] = pd.to_datetime(chart_df["date"])
fig = px.line(chart_df, x="date", y="revenue", color="product", markers=True, title="Product Revenue Trend")
st.plotly_chart(fig, use_container_width=True)

question = st.text_area(
    "자연어 질문/요청",
    value="최근 D2C 매출과 ROAS를 분석하고 경쟁사 프로모션을 고려한 다음 주 액션을 제안해줘",
    height=100,
)

if st.button("Agent 실행", type="primary"):
    with st.spinner("멀티 에이전트가 검색, 분석, 검증, 액션 제안을 수행 중입니다..."):
        orchestrator = D2CAgentOrchestrator(sales_path=sales_path, competitor_path=comp_path)
        result = orchestrator.run(question)
        st.session_state["result"] = result

if "result" in st.session_state:
    result = st.session_state["result"]
    st.subheader("최종 답변")
    st.write(result["final_answer"])

    st.subheader("액션 아이템")
    for a in result.get("actions", []):
        st.markdown(f"- {a}")

    st.subheader("에이전트 실행 Trace")
    for r in result.get("results", []):
        with st.expander(f"{r['agent']} / confidence={r['confidence']}"):
            st.write(r["summary"])
            st.json(r.get("data", {}))
            st.write("Evidence:", r.get("evidence", []))

    st.subheader("그래프 메모리 강화 상태")
    st.json(result.get("memory_stats", {}))
    mem = GraphMemory()
    st.write("RAG 데이터검색 이후 추천되는 다음 업무 흐름:")
    st.json(mem.recommend_next("RAG 데이터검색", "search_agent"))

    c1, c2, c3 = st.columns(3)
    with c1:
        word = generate_word_report(result)
        st.download_button("Word 보고서 다운로드", data=word.read_bytes(), file_name=word.name)
    with c2:
        ppt = generate_ppt_report(result)
        st.download_button("PPT 보고서 다운로드", data=ppt.read_bytes(), file_name=ppt.name)
    with c3:
        gexf = Path(result["graph_gexf"])
        st.download_button("Graph GEXF 다운로드", data=gexf.read_bytes(), file_name=gexf.name)

    with st.expander("Raw JSON"):
        st.code(json.dumps(result, ensure_ascii=False, indent=2), language="json")
