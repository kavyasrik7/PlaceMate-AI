"""End-to-end ingestion pipeline: structured SQLite loading + deduplicated chunk export."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.config import (
    ADVERSARIAL_QUESTIONS_PATH,
    CHUNKS_JSON_PATH,
    DB_PATH,
    EVAL_QUESTIONS_PATH,
    INGESTION_REPORT_PATH,
)
from backend.db.schema import init_db
from backend.ingestion.chunker import (
    build_conflict_chunks,
    build_eligibility_chunks,
    build_hiring_chunks,
    build_interview_chunks,
    build_statistics_chunk,
    build_trend_chunks,
    content_hash,
    deduplicate_chunks,
)
from backend.ingestion.dataset_source import (
    ADVERSARIAL_QUERIES,
    COMPANY_PROFILES,
    CONFLICTING_RECORDS,
    DATASET_METADATA,
    EVALUATION_QUESTIONS,
    HIRING_DISTRIBUTION,
    INTERVIEW_EXPERIENCES,
    OVERALL_STATISTICS,
    PLACEMENT_TRENDS,
)


def run_ingestion_pipeline(
    db_path: Path | str = DB_PATH,
    chunks_path: Path | str = CHUNKS_JSON_PATH,
    eval_path: Path | str = EVAL_QUESTIONS_PATH,
    adversarial_path: Path | str = ADVERSARIAL_QUESTIONS_PATH,
    report_path: Path | str = INGESTION_REPORT_PATH,
    simulate_3x_interview_duplication: bool = True,
) -> dict[str, Any]:
    """Populate SQLite tables, generate deduplicated chunks, and export eval sets."""
    conn = init_db(db_path=db_path, reset=True)
    try:
        # 1. Insert Section 1: Company Eligibility Profiles
        conn.executemany(
            """
            INSERT INTO companies (
                company, raw_name, min_cgpa, max_backlogs, package_lpa,
                bond_years, key_topics, tech_focus, source_section, source_page
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["company"],
                    r["raw_name"],
                    r["min_cgpa"],
                    r["max_backlogs"],
                    r["package_lpa"],
                    r["bond_years"],
                    r["key_topics"],
                    r["tech_focus"],
                    r["section"],
                    r["page"],
                )
                for r in COMPANY_PROFILES
            ],
        )

        # 2. Insert Section 2: Deduplicated Interview Experiences
        raw_round_count = 0
        dedup_round_count = 0
        seen_round_hashes: set[str] = set()
        multiplier = 3 if simulate_3x_interview_duplication else 1
        for exp in INTERVIEW_EXPERIENCES:
            for _ in range(multiplier):
                for rnd in exp["rounds"]:
                    raw_round_count += 1
                    r_hash = content_hash(
                        f"{exp['company']}|{rnd['round_number']}|{rnd['details']}|{exp['tip']}"
                    )
                    if r_hash in seen_round_hashes:
                        continue
                    seen_round_hashes.add(r_hash)
                    dedup_round_count += 1
                    page = (
                        exp.get("tip_page", exp["page"])
                        if rnd["round_number"] == len(exp["rounds"])
                        else exp["page"]
                    )
                    conn.execute(
                        """
                        INSERT INTO interview_experiences (
                            company, technical_focus, round_number, round_name,
                            details, tip, content_hash, source_section, source_page
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            exp["company"],
                            exp["technical_focus"],
                            rnd["round_number"],
                            rnd["round_name"],
                            rnd["details"],
                            exp["tip"],
                            r_hash,
                            exp["section"],
                            page,
                        ),
                    )

        # 3. Insert Section 3: Hiring Distribution
        conn.executemany(
            """
            INSERT INTO hiring_distribution (
                company, sde, analyst, officer, intern, total,
                has_chart, chart_page, table_page
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["company"],
                    r["sde"],
                    r["analyst"],
                    r["officer"],
                    r["intern"],
                    r["total"],
                    1 if r["has_chart"] else 0,
                    r["chart_page"],
                    r["table_page"],
                )
                for r in HIRING_DISTRIBUTION
            ],
        )

        # 4. Insert Section 5: Placement Trends (normalized by year)
        trend_rows_inserted = 0
        for r in PLACEMENT_TRENDS:
            for year, key in [(2021, "y2021"), (2022, "y2022"), (2023, "y2023"), (2024, "y2024")]:
                conn.execute(
                    """
                    INSERT INTO placement_trends (
                        company, year, package_lpa, trend_label, source_page
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (r["company"], year, r[key], r["trend_label"], r["page"]),
                )
                trend_rows_inserted += 1

        # 5. Insert Section 6: Conflicting Records
        conn.executemany(
            """
            INSERT INTO conflicting_records (
                company, cgpa_official, cgpa_portal, package_official,
                package_portal, conflict_scope, source_page
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["company"],
                    r["cgpa_official"],
                    r["cgpa_portal"],
                    r["package_official"],
                    r["package_portal"],
                    r["conflict_scope"],
                    r["page"],
                )
                for r in CONFLICTING_RECORDS
            ],
        )

        # 6. Insert Section 7: Overall Placement Statistics
        conn.executemany(
            """
            INSERT INTO overall_statistics (
                company, avg_package, max_offers, min_offers,
                avg_cgpa_cutoff, bond_free, source_page
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["company"],
                    r["avg_package"],
                    r["max_offers"],
                    r["min_offers"],
                    r["avg_cgpa_cutoff"],
                    1 if r["bond_free"] else 0,
                    r["page"],
                )
                for r in OVERALL_STATISTICS
            ],
        )

        # 7. Build Section-10-aligned semantic chunks (eval & adversarial excluded!)
        elig_chunks = build_eligibility_chunks(COMPANY_PROFILES)
        int_chunks, int_raw_chunks, int_dups_removed = build_interview_chunks(
            INTERVIEW_EXPERIENCES,
            simulate_source_duplication=simulate_3x_interview_duplication,
        )
        hire_chunks = build_hiring_chunks(HIRING_DISTRIBUTION)
        stats_chunks = build_statistics_chunk(OVERALL_STATISTICS)
        trend_chunks = build_trend_chunks(PLACEMENT_TRENDS)
        conflict_chunks = build_conflict_chunks(CONFLICTING_RECORDS)

        all_chunks = (
            elig_chunks
            + int_chunks
            + hire_chunks
            + stats_chunks
            + trend_chunks
            + conflict_chunks
        )
        final_chunks, global_dups_removed = deduplicate_chunks(all_chunks)

        conn.executemany(
            """
            INSERT INTO chunks (
                chunk_id, content, content_hash, section, company,
                year, round_number, chart_type, source, conflict,
                page, token_estimate
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    c.chunk_id,
                    c.content,
                    c.content_hash,
                    c.section,
                    c.company,
                    c.year,
                    c.round_number,
                    c.chart_type,
                    c.source,
                    1 if c.conflict else 0,
                    c.page,
                    c.token_estimate,
                )
                for c in final_chunks
            ],
        )

        run_ts = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO ingestion_runs (
                run_timestamp, source_mode, companies_count,
                interview_rounds_raw, interview_rounds_deduped,
                hiring_rows_count, trend_rows_count,
                conflict_rows_count, stats_rows_count, chunks_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_ts,
                "canonical_pdf_verified",
                len(COMPANY_PROFILES),
                raw_round_count,
                dedup_round_count,
                len(HIRING_DISTRIBUTION),
                trend_rows_inserted,
                len(CONFLICTING_RECORDS),
                len(OVERALL_STATISTICS),
                len(final_chunks),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    # Export JSON artifacts for downstream RAG indexing & evaluation
    chunks_out = Path(chunks_path)
    chunks_out.parent.mkdir(parents=True, exist_ok=True)
    chunks_out.write_text(
        json.dumps([c.to_dict() for c in final_chunks], indent=2),
        encoding="utf-8",
    )

    eval_out = Path(eval_path)
    eval_out.parent.mkdir(parents=True, exist_ok=True)
    eval_out.write_text(
        json.dumps(EVALUATION_QUESTIONS, indent=2),
        encoding="utf-8",
    )

    adv_out = Path(adversarial_path)
    adv_out.parent.mkdir(parents=True, exist_ok=True)
    adv_out.write_text(
        json.dumps(ADVERSARIAL_QUERIES, indent=2),
        encoding="utf-8",
    )

    section_breakdown: dict[str, int] = {}
    for c in final_chunks:
        section_breakdown[c.section] = section_breakdown.get(c.section, 0) + 1

    report = {
        "dataset": DATASET_METADATA,
        "run_timestamp": run_ts,
        "database_path": str(db_path),
        "chunks_path": str(chunks_out),
        "counts": {
            "companies": len(COMPANY_PROFILES),
            "interview_rounds_raw": raw_round_count,
            "interview_rounds_deduped": dedup_round_count,
            "interview_duplicates_removed": int_dups_removed,
            "hiring_rows": len(HIRING_DISTRIBUTION),
            "trend_rows": trend_rows_inserted,
            "conflict_rows": len(CONFLICTING_RECORDS),
            "overall_stats_rows": len(OVERALL_STATISTICS),
            "total_chunks": len(final_chunks),
            "global_duplicates_removed": global_dups_removed,
            "eval_questions_excluded_from_corpus": len(EVALUATION_QUESTIONS),
            "adversarial_queries_excluded_from_corpus": len(ADVERSARIAL_QUERIES),
        },
        "chunk_breakdown_by_section": section_breakdown,
        "section_10_target_range": "80-120",
        "within_target_range": 80 <= len(final_chunks) <= 120,
    }
    report_out = Path(report_path)
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
