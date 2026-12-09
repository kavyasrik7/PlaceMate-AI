# PlaceMate AI — Hybrid RAG-Based Placement Intelligence Assistant

An AI-powered placement intelligence system built on `Placement_RAG_Dataset_Enhanced.pdf`, combining **deterministic SQLite analytics** with **deduplicated semantic retrieval**, **multi-hop reasoning**, **official vs. portal conflict detection**, and **out-of-corpus hallucination guardrails**.

## Current Progress
- **Day 1 (Complete)**: Verified extraction of all 9 PDF sections (pages 1–14), SQLite relational schema, Section-10-aligned deduplication & chunking pipeline (110 chunks), separate 30-question eval + 8-question adversarial sets, and `PlacementRepository` structured SQL queries.
- **Day 2 (Complete)**:
  - `HybridRetriever` (`backend/rag/retriever.py`): BM25 + L2-normalized TF-IDF cosine similarity fusion with metadata filtering (`company`, `section`, `year`, `round_number`, `chart_type`, `source`, `conflict`) and source/page citations.
  - `QueryRouter` (`backend/rag/router.py`): Intelligent routing across `SQL_ONLY`, `VECTOR_ONLY`, `HYBRID`, `CONFLICT_CHECK`, `TEMPORAL`, `OUT_OF_CORPUS`, and `SUBJECTIVE` with structured parameter & entity extraction.

## Quick Start & Verification

```bash
python -m backend.ingestion.run_ingestion
python -m unittest discover -s tests -v
```

See [5_DAY_ROADMAP.md](docs/5_DAY_ROADMAP.md) for the full 5-day build schedule.
