from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from .agents import SearchAgent, DataAnalysisAgent, ScenarioAgent, ValidationAgent, InsightAgent, AgentResult
from .config import DATA_DIR
from .graph_memory import GraphMemory, Activity
from .llm import LLMClient
from .rag import SimpleRAG


class D2CAgentOrchestrator:
    """Multi-agent workflow: search -> analysis/scenario -> validation -> insight."""

    def __init__(self, sales_path: Path | None = None, competitor_path: Path | None = None):
        self.llm = LLMClient()
        self.rag = SimpleRAG()
        self.memory = GraphMemory()
        self.sales_path = sales_path or DATA_DIR / "sample_d2c_sales.csv"
        self.competitor_path = competitor_path or DATA_DIR / "competitor_promos.csv"
        self.sales = pd.read_csv(self.sales_path)
        self.competitors = pd.read_csv(self.competitor_path)
        self.search_agent = SearchAgent(self.llm, self.rag)
        self.analysis_agent = DataAnalysisAgent(self.llm, self.rag)
        self.scenario_agent = ScenarioAgent(self.llm, self.rag)
        self.validation_agent = ValidationAgent(self.llm, self.rag)
        self.insight_agent = InsightAgent(self.llm, self.rag)

    def decompose_task(self, question: str) -> list[str]:
        q = question.lower()
        steps = ["RAG 데이터검색"]
        if any(k in q for k in ["매출", "성과", "원인", "분석", "roas", "cvr", "전환"]):
            steps.append("D2C KPI 분석")
        if any(k in q for k in ["시나리오", "프로모션", "경쟁", "손익", "예측"]):
            steps.append("프로모션 시나리오")
        steps += ["분석 검증", "인사이트/액션 제안", "그래프 메모리 강화"]
        return steps

    def run(self, question: str) -> dict[str, Any]:
        activities: list[Activity] = []
        steps = self.decompose_task(question)

        search = self.search_agent.run(question)
        activities.append(Activity("RAG 데이터검색", self.search_agent.name, search.data))
        results: list[AgentResult] = [search]

        analysis = self.analysis_agent.run(question, self.sales, self.competitors)
        activities.append(Activity("D2C KPI 분석", self.analysis_agent.name, analysis.data))
        results.append(analysis)

        scenario = self.scenario_agent.run(question, self.sales)
        activities.append(Activity("프로모션 시나리오", self.scenario_agent.name, scenario.data))
        results.append(scenario)

        validation = self.validation_agent.run(results)
        activities.append(Activity("분석 검증", self.validation_agent.name, validation.data, success=validation.confidence >= 0.6))
        results.append(validation)

        insight = self.insight_agent.run(question, results)
        activities.append(Activity("인사이트/액션 제안", self.insight_agent.name, insight.data))
        results.append(insight)

        output = {
            "question": question,
            "steps": steps,
            "results": [r.__dict__ for r in results],
            "final_answer": insight.summary,
            "actions": insight.data.get("actions", []),
            "memory_before_recommendation": self.memory.recommend_next("RAG 데이터검색", self.search_agent.name),
        }
        self.memory.reinforce_trace(question, activities, output)
        output["memory_stats"] = self.memory.stats()
        output["graph_gexf"] = str(self.memory.export_gexf())
        return output
