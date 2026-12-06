# PlaceMate AI — 5-Day Build Roadmap & Architecture

## Overview
**PlaceMate AI** is a Hybrid RAG-Based Placement Intelligence Assistant built on `Placement_RAG_Dataset_Enhanced.pdf` (14 pages, 9 content sections, 20 company profiles, 30 official evaluation queries, and 8 adversarial out-of-corpus tests).

Instead of treating the PDF as flat text, PlaceMate AI combines:
- **Structured SQLite Analytics Store** for deterministic filtering, aggregations, eligibility checks, multi-hop joins, and temporal comparisons.
- **Deduplicated Semantic Chunk Store** following Section 10's optimal chunking strategy (~80–120 chunks instead of 400+ unoptimized chunks), with rich metadata (`company`, `section`, `year`, `source`, `conflict`, `page`).
- **Intelligent Query Router & Grounded Synthesizer** that selects SQL, Vector/BM25, or Hybrid execution, flags official vs. portal conflicts, refuses out-of-corpus queries gracefully, and cites exact sections and page numbers.

---

## 5-Day Execution Plan

### Day 1: Architecture, Verified Knowledge Base & Ingestion Pipeline *(Completed Today)*
- Scaffold modular `placemate_ai/` workspace (`backend/`, `data/`, `tests/`, `docs/`).
- Extract and verify all 9 dataset sections across pages 1–14:
  - 20 company eligibility profiles (preserving `package_lpa` from Section 1 separately from `avg_package_lpa` in Section 7).
  - 5 company interview experience profiles with deduplication support.
  - 20 hiring distribution records (SDE, Analyst, Officer, Intern, Total) converted from bar charts + tables.
  - 10 companies' 2021–2024 temporal package trends.
  - 5 conflicting record pairs (official placement cell vs. unofficial portal scrape).
  - 20 overall placement statistics records.
  - 30 official evaluation queries (`E1–E8`, `M1–M10`, `H1–H7`, `X1–X5`) + 8 adversarial out-of-corpus tests stored outside the retrieval corpus.
- Build SQLite schema + deterministic ingestion/chunking pipeline (`backend/ingestion/pipeline.py`) producing ~96 deduplicated chunks matching Section 10's 80–120 target.
- Build structured SQL query layer (`backend/db/queries.py`) for eligibility, comparisons, trends, hiring, and conflict lookups.
- Verify everything with automated `unittest` suite.

### Day 2: Hybrid Retrieval Engine & Intelligent Query Router
- Implement local + embedding-backed vector/BM25 retriever (`backend/rag/retriever.py`) with metadata filtering (`company`, `section`, `year`, `source`, `conflict`).
- Implement `QueryRouter` (`backend/rag/router.py`) classifying user questions into:
  - `SQL_ONLY` (eligibility, counts, sorting, min/max, bond-free, ratios)
  - `VECTOR_ONLY` (interview rounds, preparation tips, qualitative descriptions)
  - `HYBRID` (multi-hop queries combining eligibility + hiring + interviews + trends)
  - `CONFLICT_CHECK` (queries touching TCS, Amazon, Google, Infosys, Microsoft CGPA/package)
  - `OUT_OF_CORPUS` / `SUBJECTIVE` (graceful fallback / balanced objective comparison)
- Unit-test routing accuracy across all 30 evaluation queries.

### Day 3: Multi-Hop Reasoning, Conflict Detection, Guardrails & FastAPI Backend
- Implement `HybridOrchestrator` (`backend/rag/orchestrator.py`) executing multi-step SQL + Vector pipelines and computing derived metrics (e.g., package-to-CGPA ratio, 2021–2024 growth).
- Implement `ConflictDetector` ensuring both official and portal records are surfaced with source attribution (`Section 1` vs `Section 6`).
- Implement `HallucinationGuard` + citation formatter (`Section X, Page Y`).
- Expose FastAPI REST endpoints (`/api/chat`, `/api/eligibility`, `/api/compare`, `/api/analytics`, `/api/conflicts`, `/api/interviews`, `/api/evaluate`).

### Day 4: Modern Interactive Placement Dashboard (Frontend)
- Build a clean React + Tailwind + Recharts web dashboard (`frontend/`):
  - **AI Placement Chatbot**: Markdown responses, query-route badges (`SQL` / `Vector` / `Hybrid`), source citation chips, and conflict warning cards.
  - **Smart Eligibility Checker**: Interactive CGPA & backlog inputs, bond-free filter, tech-focus filter, ranked eligible companies.
  - **Company Comparison Matrix**: Multi-company side-by-side comparison (eligibility, packages, bond, tech focus, role distribution, 4-year trend).
  - **Interview Prep Hub**: Company-wise rounds, topics, and preparation tips.
  - **Placement Analytics Dashboard**: Interactive bar, grouped, and trend line charts for packages, hiring roles, and 2021–2024 growth.

### Day 5: Full 30-Question Evaluation Harness, Edge Cases & Final Polish
- Build automated evaluation runner scoring all 30 official queries (`E1–X5`) and 8 adversarial queries on accuracy, conflict detection, fallback behavior, and source citation fidelity.
- Fix any edge cases (e.g., `"IT service firms"` category query `M3`, `"Samsung R&D;"` alias handling, `"CGPA 5.0"` threshold edge case `X3`).
- Final end-to-end UI & API testing and README documentation.
