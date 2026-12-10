"""Hallucination prevention, out-of-corpus fallbacks, and subjective-query guardrails."""

from __future__ import annotations

from typing import Any

from backend.db.queries import PlacementRepository
from backend.rag.conflict_detector import ConflictAlert


class HallucinationGuard:
    """Prevents fabricated answers on out-of-corpus, scope-boundary, partial, and subjective queries."""

    OUT_OF_CORPUS_MESSAGES = {
        "visit_date": (
            "I don't have enough information in the provided documents to answer that. "
            "The dataset does not contain campus visit dates or upcoming recruitment schedules."
        ),
        "institution_specific": (
            "I don't have enough information in the provided documents to answer that. "
            "The dataset does not contain institution-specific (e.g., SVECW) historical student placement counts."
        ),
        "real_time_market": (
            "I don't have enough information in the provided documents to answer that. "
            "The dataset does not contain real-time financial market or stock price data."
        ),
        "work_mode": (
            "I don't have enough information in the provided documents to answer that. "
            "The dataset does not contain work-mode policies such as work-from-home, hybrid, or on-site status."
        ),
    }

    @classmethod
    def out_of_corpus_answer(
        cls,
        sub_intent: str,
        repo: PlacementRepository,
    ) -> tuple[str, list[str]]:
        if sub_intent == "scope_boundary":
            top_company = repo.list_companies()[0]
            msg = (
                "I don't have enough information in the provided documents to determine which company "
                "pays the highest in the world. This corpus covers only the **20 listed companies** "
                "in the placement dataset — within those listed companies, the highest official Section 1 "
                f"package is **{top_company['company']}** at **{top_company['package_lpa']} LPA** "
                "(note: unofficial portal data in Section 6 lists Google at 45.0 LPA vs. 42.0 LPA official)."
            )
            return msg, [
                "Section 1: Company Eligibility Profiles, Page 2",
                "Section 6: Conflicting Data, Page 10",
                "Section 8: Adversarial & Out-of-Corpus Test Queries, Page 12",
            ]

        msg = cls.OUT_OF_CORPUS_MESSAGES.get(
            sub_intent,
            "I don't have enough information in the provided documents to answer that question.",
        )
        return msg, ["Section 8: Adversarial & Out-of-Corpus Test Queries, Page 12"]

    @staticmethod
    def below_threshold_answer(cgpa: float, repo: PlacementRepository) -> tuple[str, list[str]]:
        companies = repo.list_companies()
        lowest = min(companies, key=lambda c: c["min_cgpa"])
        msg = (
            f"No company in this dataset has a CGPA cutoff <= **{cgpa}**. "
            f"The lowest recorded official CGPA cutoff is **{lowest['company']}** at **{lowest['min_cgpa']}** "
            f"(allowing up to **{lowest['max_backlogs']}** backlog, package **{lowest['package_lpa']} LPA**)."
        )
        return msg, [
            "Section 1: Company Eligibility Profiles, Page 2",
            "Section 8: Adversarial & Out-of-Corpus Test Queries, Page 12",
        ]

    @staticmethod
    def partial_language_answer(company: str, repo: PlacementRepository) -> tuple[str, list[str]]:
        profile = repo.get_company_profile(company)
        prep = repo.get_interview_prep(company)
        if not profile:
            return (
                f"I don't have enough information in the provided documents about '{company}'.",
                [],
            )
        citations = ["Section 1: Company Eligibility Profiles, Page 2"]
        rounds_note = ""
        if prep:
            citations.append(f"Section 2: Interview Experience Summaries, Pages {', '.join(map(str, prep['pages']))}")
            rounds_note = f" Interview Tip: {prep['tip']}"
        msg = (
            f"For **{profile['company']}**, the dataset lists **{profile['tech_focus']}** as the primary technical focus "
            f"(key topics: **{profile['key_topics']}**), rather than specifying a required programming language. "
            f"I cannot name a specific mandatory language because none is stated in the provided documents.{rounds_note}"
        )
        return msg, citations

    @staticmethod
    def subjective_comparison_answer(
        companies: list[str],
        comparisons: list[dict[str, Any]],
        conflicts: list[ConflictAlert],
    ) -> tuple[str, list[str]]:
        if len(comparisons) < 2:
            return (
                "Which company is better depends on your personal career goals, CGPA, and technical preferences. "
                "Please name two companies from the dataset (e.g., Google and Microsoft) for an objective side-by-side comparison.",
                [],
            )

        lines = [
            f"Whether **{' or '.join(c['profile']['company'] for c in comparisons)}** is better depends on your "
            "CGPA, preferred tech stack, bond tolerance, and role preference. "
            "Here is an objective comparison from the dataset:\n"
        ]
        for item in comparisons:
            p = item["profile"]
            h = item["hiring"]
            s = item["overall_statistics"]
            trends = item["trends"]
            trend_str = (
                f"{trends[0]['package_lpa']} -> {trends[-1]['package_lpa']} LPA ({trends[-1]['trend_label']})"
                if trends
                else "N/A"
            )
            hiring_str = (
                f"SDE {h['sde']}, Analyst {h['analyst']}, Officer {h['officer']}, Intern {h['intern']} (Total {h['total']})"
                if h
                else "N/A"
            )
            stats_str = (
                f"Avg Package {s['avg_package']} LPA, Max Offers {s['max_offers']}, Min Offers {s['min_offers']}"
                if s
                else "N/A"
            )
            lines.append(
                f"### {p['company']}\n"
                f"- **Eligibility (Official):** Min CGPA **{p['min_cgpa']}**, Max Backlogs **{p['max_backlogs']}**, "
                f"Bond **{p['bond_years']} yr(s)**\n"
                f"- **Official Package (Section 1):** **{p['package_lpa']} LPA** | **Tech Focus:** {p['tech_focus']} ({p['key_topics']})\n"
                f"- **Hiring Distribution (Section 3):** {hiring_str}\n"
                f"- **2021–2024 Trend (Section 5):** {trend_str}\n"
                f"- **Overall Placement Stats (Section 7):** {stats_str}"
            )

        if conflicts:
            lines.append("\n**Conflict Notice (Section 6):**")
            for a in conflicts:
                lines.append(f"- {a.summary}")

        citations = [
            "Section 1: Company Eligibility Profiles, Page 2",
            "Section 3: Hiring Distribution by Role, Pages 5-7",
            "Section 5: Placement Trend Data (2021-2024), Page 9",
            "Section 7: Overall Placement Statistics, Page 11",
        ]
        if conflicts:
            citations.append("Section 6: Conflicting Data, Page 10")
        return "\n".join(lines), citations
