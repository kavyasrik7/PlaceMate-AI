# PlaceMate AI — Hybrid RAG-Based Placement Intelligence Assistant

An AI-powered placement intelligence system built on `Placement_RAG_Dataset_Enhanced.pdf`, combining **deterministic SQLite analytics** with **deduplicated semantic retrieval**, **multi-hop reasoning**, **official vs. portal conflict detection**, and **out-of-corpus hallucination guardrails**.

## Current Progress (Day 1 Complete)
- Verified extraction & structured encoding of all 9 PDF sections (pages 1–14)
- SQLite relational schema (`companies`, `hiring_distribution`, `placement_trends`, `overall_statistics`, `conflicting_records`, `interview_experiences`, `chunks`, `ingestion_runs`)
- Section-10-compliant deduplication & chunking pipeline (~96 optimized chunks vs. 400+ unoptimized)
- Separate evaluation & adversarial test suites (30 official queries + 8 adversarial queries, excluded from the retrieval corpus)
- Structured query layer for eligibility checks, comparisons, trends, hiring distribution, and conflict lookups

## Quick Start (Day 1 Pipeline & Verification)

```bash
cd placemate_ai
python -m backend.ingestion.run_ingestion
python -m unittest discover -s tests -v
```

See [5_DAY_ROADMAP.md](docs/5_DAY_ROADMAP.md) for the full 5-day build schedule.
