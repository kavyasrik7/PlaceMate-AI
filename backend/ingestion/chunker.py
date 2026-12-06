"""Deduplication and Section-10-aligned chunking logic for PlaceMate AI."""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    content: str
    content_hash: str
    section: str
    company: str | None
    year: int | None
    round_number: int | None
    chart_type: str | None
    source: str
    conflict: bool
    page: int
    token_estimate: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_text(text: str) -> str:
    """Normalize whitespace and punctuation for deterministic deduplication."""
    return re.sub(r"\s+", " ", text.strip().lower())


def content_hash(text: str) -> str:
    """Generate a stable SHA-256 hash of normalized text."""
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


def estimate_tokens(text: str) -> int:
    """Estimate token count cleanly without external tokenizer dependencies."""
    words = len(text.split())
    return max(1, round(words * 1.3))


def deduplicate_chunks(chunks: list[DocumentChunk]) -> tuple[list[DocumentChunk], int]:
    """Remove duplicate chunks by normalized content hash, preserving first order."""
    seen: set[str] = set()
    unique: list[DocumentChunk] = []
    duplicates_removed = 0
    for chunk in chunks:
        if chunk.content_hash in seen:
            duplicates_removed += 1
            continue
        seen.add(chunk.content_hash)
        unique.append(chunk)
    return unique, duplicates_removed


def _make_chunk(
    chunk_id: str,
    content: str,
    *,
    section: str,
    page: int,
    company: str | None = None,
    year: int | None = None,
    round_number: int | None = None,
    chart_type: str | None = None,
    source: str = "official",
    conflict: bool = False,
) -> DocumentChunk:
    clean_content = content.strip()
    return DocumentChunk(
        chunk_id=chunk_id,
        content=clean_content,
        content_hash=content_hash(clean_content),
        section=section,
        company=company,
        year=year,
        round_number=round_number,
        chart_type=chart_type,
        source=source,
        conflict=conflict,
        page=page,
        token_estimate=estimate_tokens(clean_content),
    )


def build_eligibility_chunks(company_profiles: list[dict[str, Any]]) -> list[DocumentChunk]:
    """Section 10: Row-per-company serialization (1 row = 1 chunk, section='eligibility')."""
    chunks: list[DocumentChunk] = []
    for row in company_profiles:
        bond_desc = "No bond (0 years, bond-free)" if row["bond_years"] == 0 else f"{row['bond_years']} year(s) bond"
        text = (
            f"[Eligibility Profile | Section 1, Page {row['page']}] "
            f"Company: {row['company']} (Dataset label: {row['raw_name']}). "
            f"Minimum CGPA required: {row['min_cgpa']}. "
            f"Maximum backlogs allowed: {row['max_backlogs']}. "
            f"Official Package: {row['package_lpa']} LPA. "
            f"Bond Period: {bond_desc}. "
            f"Key Interview Topics: {row['key_topics']}. "
            f"Primary Technical Focus: {row['tech_focus']}."
        )
        slug = re.sub(r"[^a-z0-9]+", "_", row["company"].lower()).strip("_")
        chunks.append(
            _make_chunk(
                f"elig_{slug}",
                text,
                section="eligibility",
                company=row["company"],
                page=row["page"],
            )
        )
    return chunks


def build_interview_chunks(
    interview_experiences: list[dict[str, Any]],
    simulate_source_duplication: bool = False,
) -> tuple[list[DocumentChunk], int, int]:
    """Section 10: Deduplicated interview round chunks with company & round_number metadata."""
    raw_chunks: list[DocumentChunk] = []
    multiplier = 3 if simulate_source_duplication else 1

    for exp in interview_experiences:
        company = exp["company"]
        slug = re.sub(r"[^a-z0-9]+", "_", company.lower()).strip("_")
        for _ in range(multiplier):
            for rnd in exp["rounds"]:
                page = exp.get("tip_page", exp["page"]) if rnd["round_number"] == len(exp["rounds"]) else exp["page"]
                text = (
                    f"[Interview Experience | Section 2, Page {page}] "
                    f"Company: {company} | Technical Focus: {exp['technical_focus']} | "
                    f"{rnd['round_name']} (Round {rnd['round_number']} of {len(exp['rounds'])}): "
                    f"{rnd['details']}. "
                    f"Preparation Tip: {exp['tip']}"
                )
                raw_chunks.append(
                    _make_chunk(
                        f"int_{slug}_r{rnd['round_number']}",
                        text,
                        section="interview",
                        company=company,
                        round_number=rnd["round_number"],
                        page=page,
                    )
                )

    deduped, removed = deduplicate_chunks(raw_chunks)
    return deduped, len(raw_chunks), removed


def build_hiring_chunks(hiring_rows: list[dict[str, Any]]) -> list[DocumentChunk]:
    """Section 10: Hiring distribution chart/table converted to text (1 chart/row = 1 chunk)."""
    chunks: list[DocumentChunk] = []
    for row in hiring_rows:
        slug = re.sub(r"[^a-z0-9]+", "_", row["company"].lower()).strip("_")
        chart_note = (
            f"Bar chart on Page {row['chart_page']} & Data Table on Page {row['table_page']}"
            if row["has_chart"]
            else f"Hiring Distribution Data Table on Page {row['table_page']}"
        )
        page = row["chart_page"] if row["has_chart"] and row["chart_page"] else row["table_page"]
        text = (
            f"[Hiring Distribution | Section 3, {chart_note}] "
            f"Company: {row['company']}. "
            f"Role-wise Hiring Breakdown: SDE = {row['sde']}, Analyst = {row['analyst']}, "
            f"Officer = {row['officer']}, Intern = {row['intern']}. "
            f"Total Hires = {row['total']}."
        )
        chunks.append(
            _make_chunk(
                f"hire_{slug}",
                text,
                section="hiring",
                company=row["company"],
                chart_type="hiring",
                page=page,
            )
        )
    return chunks


def build_statistics_chunk(stats_rows: list[dict[str, Any]]) -> list[DocumentChunk]:
    """Section 10: Overall stats table stored as a single full-table chunk."""
    lines = [
        "[Overall Placement Statistics | Section 7, Page 11] "
        "Note: 'Avg Package' here is an aggregate placement statistic distinct from Section 1's listed package."
    ]
    for row in stats_rows:
        bond_str = "Yes" if row["bond_free"] else "No"
        lines.append(
            f"{row['company']}: Avg Package={row['avg_package']} LPA, "
            f"Max Offers={row['max_offers']}, Min Offers={row['min_offers']}, "
            f"Avg CGPA Cutoff={row['avg_cgpa_cutoff']}, Bond-free={bond_str}."
        )
    return [
        _make_chunk(
            "stats_overall_table",
            "\n".join(lines),
            section="statistics",
            company=None,
            page=11,
        )
    ]


def build_trend_chunks(trend_rows: list[dict[str, Any]]) -> list[DocumentChunk]:
    """Section 10: Row-per-company per year (1 row = 1 chunk, section='trend')."""
    chunks: list[DocumentChunk] = []
    years = [(2021, "y2021"), (2022, "y2022"), (2023, "y2023"), (2024, "y2024")]
    for row in trend_rows:
        slug = re.sub(r"[^a-z0-9]+", "_", row["company"].lower()).strip("_")
        growth_abs = round(row["y2024"] - row["y2021"], 2)
        for year, key in years:
            text = (
                f"[Placement Trend | Section 5, Page {row['page']}] "
                f"Company: {row['company']} | Year: {year} | Package: {row[key]} LPA | "
                f"3-Year Trend (2021-2024): {row['trend_label']} "
                f"(2021: {row['y2021']} LPA -> 2024: {row['y2024']} LPA, +{growth_abs} LPA)."
            )
            chunks.append(
                _make_chunk(
                    f"trend_{slug}_{year}",
                    text,
                    section="trend",
                    company=row["company"],
                    year=year,
                    page=row["page"],
                )
            )
    return chunks


def build_conflict_chunks(conflict_rows: list[dict[str, Any]]) -> list[DocumentChunk]:
    """Section 10: Keep BOTH official and portal records with conflict=True flag."""
    chunks: list[DocumentChunk] = []
    for row in conflict_rows:
        slug = re.sub(r"[^a-z0-9]+", "_", row["company"].lower()).strip("_")
        official_text = (
            f"[Conflicting Record - Official Placement Cell | Section 6 & Section 1, Page {row['page']}] "
            f"Company: {row['company']} | Source: official | Conflict Flag: {row['conflict_scope']}. "
            f"Official Min CGPA: {row['cgpa_official']} | Official Package: {row['package_official']} LPA. "
            f"(Portal lists CGPA {row['cgpa_portal']} and Package {row['package_portal']} LPA.)"
        )
        portal_text = (
            f"[Conflicting Record - Unofficial Portal Scrape | Section 6, Page {row['page']}] "
            f"Company: {row['company']} | Source: portal | Conflict Flag: {row['conflict_scope']}. "
            f"Portal Min CGPA: {row['cgpa_portal']} | Portal Package: {row['package_portal']} LPA. "
            f"(Official criteria state CGPA {row['cgpa_official']} and Package {row['package_official']} LPA.)"
        )
        chunks.append(
            _make_chunk(
                f"conflict_{slug}_official",
                official_text,
                section="conflict",
                company=row["company"],
                source="official",
                conflict=True,
                page=row["page"],
            )
        )
        chunks.append(
            _make_chunk(
                f"conflict_{slug}_portal",
                portal_text,
                section="conflict",
                company=row["company"],
                source="portal",
                conflict=True,
                page=row["page"],
            )
        )
    return chunks
