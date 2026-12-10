# PlaceMate AI — Hybrid RAG-Based Placement Intelligence Assistant

An AI-powered placement intelligence system built on `Placement_RAG_Dataset_Enhanced.pdf`, combining **deterministic SQLite analytics** with **deduplicated semantic retrieval**, **multi-hop reasoning**, **official vs. portal conflict detection**, and **out-of-corpus hallucination guardrails**.

## Current Progress
- **Day 1 (Complete)**: Verified extraction of all 9 PDF sections (pages 1–14), SQLite relational schema, Section-10-aligned deduplication & chunking pipeline (110 chunks), separate 30-question eval + 8-question adversarial sets, and `PlacementRepository` structured SQL queries.
- **Day 2 (Complete)**: `HybridRetriever` (BM25 + TF-IDF cosine similarity + metadata filters) and `QueryRouter` across all 7 route types (`SQL_ONLY`, `VECTOR_ONLY`, `HYBRID`, `CONFLICT_CHECK`, `TEMPORAL`, `OUT_OF_CORPUS`, `SUBJECTIVE`).
- **Day 3 (Complete)**:
  - `ConflictDetector` (`backend/rag/conflict_detector.py`): Dual-source Section 1 vs. Section 6 conflict detection & verification alerts.
  - `HallucinationGuard` (`backend/rag/guardrails.py`): Out-of-corpus fallbacks, scope boundaries, partial-coverage guidance, below-threshold edge cases, and subjective comparisons.
  - `HybridOrchestrator` (`backend/rag/orchestrator.py`): End-to-end multi-hop reasoning, citations, and grounded synthesis across all 30 evaluation queries and 8 adversarial queries.
  - FastAPI Backend (`backend/api/main.py`): `/api/health`, `/api/chat`, `/api/eligibility`, `/api/companies`, `/api/compare`, `/api/analytics`, `/api/conflicts`, `/api/interviews`, `/api/evaluate`.

## Quick Start & Verification

```bash
python -m backend.ingestion.run_ingestion
python -m unittest discover -s tests -v
uvicorn backend.api.main:app --reload --port 8000
```

See [5_DAY_ROADMAP.md](docs/5_DAY_ROADMAP.md) for the full 5-day build schedule.
