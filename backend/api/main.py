"""FastAPI REST backend for PlaceMate AI."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.api.schemas import ChatRequest, ChatResponse, CompareRequest, EligibilityRequest
from backend.config import ADVERSARIAL_QUESTIONS_PATH, DB_PATH, EVAL_QUESTIONS_PATH
from backend.rag.orchestrator import HybridOrchestrator


@lru_cache(maxsize=1)
def get_orchestrator() -> HybridOrchestrator:
    return HybridOrchestrator(db_path=DB_PATH)


def create_app() -> FastAPI:
    app = FastAPI(
        title="PlaceMate AI — Hybrid RAG Placement Assistant",
        version="1.0.0",
        description="Hybrid SQL + Semantic RAG backend for placement intelligence.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        orch = get_orchestrator()
        return {
            "status": "ok",
            "companies_count": len(orch.repo.list_companies()),
            "chunks_indexed": orch.retriever.num_docs,
        }

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(payload: ChatRequest) -> dict[str, Any]:
        orch = get_orchestrator()
        result = orch.answer(payload.query)
        return result.to_dict()

    @app.post("/api/eligibility")
    def check_eligibility(payload: EligibilityRequest) -> dict[str, Any]:
        orch = get_orchestrator()
        eligible = orch.repo.check_eligibility(
            cgpa=payload.cgpa,
            backlogs=payload.backlogs,
            bond_free_only=payload.bond_free_only,
            tech_focus=payload.tech_focus,
        )
        conflicts = orch.conflict_detector.check_companies([c["company"] for c in eligible])
        return {
            "cgpa": payload.cgpa,
            "backlogs": payload.backlogs,
            "bond_free_only": payload.bond_free_only,
            "tech_focus": payload.tech_focus,
            "eligible_count": len(eligible),
            "eligible_companies": eligible,
            "conflicts": [c.to_dict() for c in conflicts],
            "citation": "Section 1: Company Eligibility Profiles, Page 2",
        }

    @app.get("/api/companies")
    def list_companies() -> dict[str, Any]:
        orch = get_orchestrator()
        return {"companies": orch.repo.list_companies()}

    @app.post("/api/compare")
    def compare_companies(payload: CompareRequest) -> dict[str, Any]:
        orch = get_orchestrator()
        comparisons = orch.repo.compare_companies(payload.companies)
        if not comparisons:
            raise HTTPException(status_code=404, detail="None of the requested companies were found.")
        conflicts = orch.conflict_detector.check_companies(
            [c["profile"]["company"] for c in comparisons]
        )
        return {
            "comparisons": comparisons,
            "conflicts": [c.to_dict() for c in conflicts],
        }

    @app.get("/api/analytics")
    def analytics() -> dict[str, Any]:
        orch = get_orchestrator()
        return orch.repo.get_analytics_bundle()

    @app.get("/api/conflicts")
    def conflicts(company: str | None = Query(default=None)) -> dict[str, Any]:
        orch = get_orchestrator()
        alerts = (
            orch.conflict_detector.check_companies([company])
            if company
            else orch.conflict_detector.list_all()
        )
        return {
            "count": len(alerts),
            "conflicts": [a.to_dict() for a in alerts],
            "citation": "Section 6: Conflicting Data, Page 10",
        }

    @app.get("/api/interviews")
    def list_interviews() -> dict[str, Any]:
        orch = get_orchestrator()
        items = []
        for c in ("TCS", "Amazon", "Google", "Infosys", "Microsoft"):
            prep = orch.repo.get_interview_prep(c)
            if prep:
                items.append(prep)
        return {"interviews": items}

    @app.get("/api/interviews/{company}")
    def get_interview(company: str) -> dict[str, Any]:
        orch = get_orchestrator()
        prep = orch.repo.get_interview_prep(company)
        if not prep:
            profile = orch.repo.get_company_profile(company)
            if not profile:
                raise HTTPException(status_code=404, detail=f"Company '{company}' not found.")
            return {
                "company": profile["company"],
                "technical_focus": profile["tech_focus"],
                "key_topics": profile["key_topics"],
                "rounds": [],
                "tip": (
                    f"Detailed round narratives are not in Section 2 for {profile['company']}; "
                    f"focus on {profile['key_topics']} (Section 1, Page 2)."
                ),
                "section": "Section 1: Company Eligibility Profiles",
                "pages": [2],
            }
        return prep

    @app.get("/api/evaluate")
    def run_evaluation_preview() -> dict[str, Any]:
        orch = get_orchestrator()
        eval_qs = json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
        adv_qs = json.loads(ADVERSARIAL_QUESTIONS_PATH.read_text(encoding="utf-8"))

        eval_results = []
        for item in eval_qs:
            res = orch.answer(item["query"])
            eval_results.append(
                {
                    "id": item["id"],
                    "difficulty": item["difficulty"],
                    "rag_skill": item["rag_skill"],
                    "query": item["query"],
                    "route": res.route,
                    "sub_intent": res.sub_intent,
                    "is_fallback": res.is_fallback,
                    "citations": res.citations,
                    "conflicts_count": len(res.conflicts),
                    "answer": res.answer,
                }
            )

        adv_results = []
        for item in adv_qs:
            res = orch.answer(item["query"])
            adv_results.append(
                {
                    "id": item["id"],
                    "type": item["type"],
                    "query": item["query"],
                    "route": res.route,
                    "is_fallback": res.is_fallback,
                    "citations": res.citations,
                    "answer": res.answer,
                }
            )

        return {
            "official_eval_count": len(eval_results),
            "adversarial_count": len(adv_results),
            "official_results": eval_results,
            "adversarial_results": adv_results,
        }

    return app


app = create_app()
