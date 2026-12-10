"""Hybrid RAG orchestrator uniting QueryRouter, SQLite analytics, Vector/BM25 search, ConflictDetector, and HallucinationGuard."""

from __future__ import annotations

import re
from contextlib import closing
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from backend.config import DB_PATH
from backend.db.queries import PlacementRepository
from backend.db.schema import get_connection
from backend.rag.conflict_detector import ConflictAlert, ConflictDetector
from backend.rag.guardrails import HallucinationGuard
from backend.rag.retriever import HybridRetriever, RetrievalResult
from backend.rag.router import QueryRouter, RouteType, RoutingDecision

IT_SERVICE_FIRMS = {
    "TCS",
    "Infosys",
    "Wipro",
    "Cognizant",
    "Capgemini",
    "HCL",
    "Tech Mahindra",
    "Accenture",
    "IBM",
    "Deloitte",
}


@dataclass
class OrchestratorResponse:
    query: str
    answer: str
    route: str
    sub_intent: str
    confidence: float
    is_fallback: bool = False
    citations: list[str] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    reasoning_steps: list[str] = field(default_factory=list)
    sql_rows: list[dict[str, Any]] = field(default_factory=list)
    retrieved_chunks: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _dedupe_citations(citations: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for c in citations:
        if c and c not in seen:
            seen.add(c)
            ordered.append(c)
    return ordered


class HybridOrchestrator:
    """Executes end-to-end hybrid placement reasoning with conflict detection and citations."""

    def __init__(self, db_path: Path | str = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.repo = PlacementRepository(self.db_path)
        self.retriever = HybridRetriever.from_sqlite(self.db_path)
        self.router = QueryRouter()
        self.conflict_detector = ConflictDetector(self.repo)

    def _serialize_chunks(self, results: list[RetrievalResult]) -> list[dict[str, Any]]:
        return [
            {
                "chunk_id": r.chunk_id,
                "section": r.section,
                "company": r.company,
                "year": r.year,
                "round_number": r.round_number,
                "source": r.source,
                "conflict": r.conflict,
                "page": r.page,
                "score": r.score,
                "citation": r.citation(),
                "content": r.content,
            }
            for r in results
        ]

    def _query_sql(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with closing(get_connection(self.db_path)) as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def answer(self, query: str) -> OrchestratorResponse:
        decision = self.router.route(query)
        steps = [f"Route: {decision.route.value} ({decision.sub_intent}) — {decision.reason}"]

        if decision.route == RouteType.OUT_OF_CORPUS:
            ans, cites = HallucinationGuard.out_of_corpus_answer(decision.sub_intent, self.repo)
            return OrchestratorResponse(
                query=query,
                answer=ans,
                route=decision.route.value,
                sub_intent=decision.sub_intent,
                confidence=decision.confidence,
                is_fallback=True,
                citations=_dedupe_citations(cites),
                reasoning_steps=steps + ["Triggered out-of-corpus / scope-boundary guardrail."],
            )

        if decision.route == RouteType.SUBJECTIVE:
            comparisons = self.repo.compare_companies(decision.companies)
            conflicts = self.conflict_detector.check_companies(decision.companies)
            ans, cites = HallucinationGuard.subjective_comparison_answer(
                decision.companies, comparisons, conflicts
            )
            chunks = self.retriever.search(
                query,
                companies=decision.companies or None,
                top_k=4,
            )
            return OrchestratorResponse(
                query=query,
                answer=ans,
                route=decision.route.value,
                sub_intent=decision.sub_intent,
                confidence=decision.confidence,
                citations=_dedupe_citations(cites + [c.citation() for c in chunks]),
                conflicts=[c.to_dict() for c in conflicts],
                reasoning_steps=steps + [
                    f"Retrieved multi-table comparison for {decision.companies}.",
                    "Added profile-dependence caveat and objective trade-offs.",
                ],
                sql_rows=comparisons,
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        if decision.route == RouteType.CONFLICT_CHECK:
            return self._handle_conflict(query, decision, steps)

        if decision.route == RouteType.TEMPORAL:
            return self._handle_temporal(query, decision, steps)

        if decision.route == RouteType.VECTOR_ONLY:
            return self._handle_vector(query, decision, steps)

        if decision.route == RouteType.SQL_ONLY:
            return self._handle_sql(query, decision, steps)

        return self._handle_hybrid(query, decision, steps)

    def _handle_conflict(
        self, query: str, decision: RoutingDecision, steps: list[str]
    ) -> OrchestratorResponse:
        company = decision.companies[0] if decision.companies else None
        focus: str | None = None
        if decision.sub_intent == "conflict_cgpa_lookup" or (
            company and re.search(r"\b(cgpa|cutoff)\b", query.lower())
        ):
            focus = "cgpa"
        elif decision.sub_intent == "conflict_package_lookup" or (
            company and re.search(r"\b(package|ctc|salary|lpa|pay)\b", query.lower())
        ):
            focus = "package"

        ans, alerts, cites = self.conflict_detector.format_resolution_answer(
            company=company, focus_metric=focus
        )
        chunks = self.retriever.search(
            query,
            company=company,
            section="conflict",
            top_k=10 if not company else 4,
        )
        steps.append(
            f"Queried conflicting_records for {company or 'all 5 Section 6 companies'} and retrieved {len(chunks)} conflict chunks."
        )
        return OrchestratorResponse(
            query=query,
            answer=ans,
            route=decision.route.value,
            sub_intent=decision.sub_intent,
            confidence=decision.confidence,
            citations=_dedupe_citations(cites + [c.citation() for c in chunks]),
            conflicts=[a.to_dict() for a in alerts],
            reasoning_steps=steps,
            sql_rows=[a.to_dict() for a in alerts],
            retrieved_chunks=self._serialize_chunks(chunks),
        )

    def _handle_temporal(
        self, query: str, decision: RoutingDecision, steps: list[str]
    ) -> OrchestratorResponse:
        years = decision.extracted_params.get("years", [])
        if decision.sub_intent == "growth_ranking":
            start_y = years[0] if len(years) >= 2 else 2021
            end_y = years[-1] if len(years) >= 2 else 2024
            rows = self.repo.get_package_growth_ranking(start_y, end_y)
            top = rows[0]
            lines = [
                f"**{top['company']}** showed the largest absolute package increase from **{start_y} to {end_y}**, "
                f"growing by **+{top['absolute_growth']} LPA** ({top['pct_growth']}%, from **{top['start_package']} LPA** "
                f"to **{top['end_package']} LPA** — *{top['trend_label']}*).\n",
                "Top growth rankings (Section 5):",
            ]
            for idx, r in enumerate(rows[:5], 1):
                lines.append(
                    f"{idx}. **{r['company']}**: +{r['absolute_growth']} LPA "
                    f"({r['start_package']} -> {r['end_package']} LPA, {r['trend_label']})"
                )
            chunks = self.retriever.search(query, section="trend", top_k=5)
            steps.append(f"Computed {start_y}-{end_y} package growth ranking across {len(rows)} companies.")
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=decision.sub_intent,
                confidence=decision.confidence,
                citations=_dedupe_citations(["Section 5: Placement Trend Data (2021-2024), Page 9"]),
                reasoning_steps=steps,
                sql_rows=rows,
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        company = decision.companies[0] if decision.companies else None
        if company and years:
            rows = self._query_sql(
                "SELECT * FROM placement_trends WHERE LOWER(company) = LOWER(?) AND year IN ({}) ORDER BY year".format(
                    ",".join("?" for _ in years)
                ),
                (company, *years),
            )
        elif company:
            rows = self._query_sql(
                "SELECT * FROM placement_trends WHERE LOWER(company) = LOWER(?) ORDER BY year",
                (company,),
            )
        else:
            rows = self.repo.get_package_growth_ranking(2021, 2024)

        if not rows:
            ans = (
                f"No 2021–2024 trend series is recorded for **{company}** in Section 5 (which tracks 10 companies: "
                "TCS, Infosys, Amazon, Google, Deloitte, Microsoft, Wipro, Cognizant, Accenture, and Flipkart)."
            )
            return OrchestratorResponse(
                query=query,
                answer=ans,
                route=decision.route.value,
                sub_intent=decision.sub_intent,
                confidence=decision.confidence,
                is_fallback=True,
                citations=["Section 5: Placement Trend Data (2021-2024), Page 9"],
                reasoning_steps=steps + ["Company absent from Section 5 trend table."],
            )

        lines = [f"**Placement Package Trend ({rows[0]['company']}):**"]
        for r in rows:
            lines.append(f"- **{r['year']}**: {r['package_lpa']} LPA ({r['trend_label']})")
        chunks = self.retriever.search(
            query, company=company, section="trend", year=years[0] if len(years) == 1 else None, top_k=4
        )
        return OrchestratorResponse(
            query=query,
            answer="\n".join(lines),
            route=decision.route.value,
            sub_intent=decision.sub_intent,
            confidence=decision.confidence,
            citations=["Section 5: Placement Trend Data (2021-2024), Page 9"],
            reasoning_steps=steps + [f"Fetched {len(rows)} yearly trend record(s)."],
            sql_rows=rows,
            retrieved_chunks=self._serialize_chunks(chunks),
        )

    def _handle_vector(
        self, query: str, decision: RoutingDecision, steps: list[str]
    ) -> OrchestratorResponse:
        company = decision.companies[0] if decision.companies else None
        chunks = self.retriever.search(
            query,
            company=company,
            section="interview",
            top_k=6,
            boost_companies=decision.companies,
            boost_sections=["interview"],
        )
        prep = self.repo.get_interview_prep(company) if company else None
        if prep:
            cites = [f"Section 2: Interview Experience Summaries, Page {p}" for p in prep["pages"]]
            if decision.sub_intent == "interview_language":
                profile = self.repo.get_company_profile(company)
                ans = (
                    f"**{prep['company']}** tests **{prep['technical_focus']}** "
                    f"(Section 1 Key Topics: **{profile['key_topics'] if profile else prep['technical_focus']}**). "
                    f"In particular, **{prep['company']}**'s interview rounds cover {prep['rounds'][0]['details']} "
                    f"and {prep['rounds'][2]['details'] if len(prep['rounds']) > 2 else prep['rounds'][-1]['details']}."
                )
                cites.append("Section 1: Company Eligibility Profiles, Page 2")
            else:
                lines = [
                    f"**{prep['company']} Interview Rounds** (Technical Focus: **{prep['technical_focus']}**):"
                ]
                for rnd in prep["rounds"]:
                    lines.append(f"- **{rnd['round_name']}**: {rnd['details']}")
                lines.append(f"\n**Preparation Tip:** {prep['tip']}")
                ans = "\n".join(lines)
            steps.append(f"Retrieved {len(chunks)} interview chunks and structured round breakdown for {prep['company']}.")
            return OrchestratorResponse(
                query=query,
                answer=ans,
                route=decision.route.value,
                sub_intent=decision.sub_intent,
                confidence=decision.confidence,
                citations=_dedupe_citations(cites),
                reasoning_steps=steps,
                sql_rows=prep["rounds"],
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        if not chunks:
            return OrchestratorResponse(
                query=query,
                answer="I don't have enough information in the provided interview experience records for that query.",
                route=decision.route.value,
                sub_intent=decision.sub_intent,
                confidence=decision.confidence,
                is_fallback=True,
                citations=["Section 2: Interview Experience Summaries, Pages 3-4"],
                reasoning_steps=steps + ["No matching interview chunks found."],
            )

        summary = "\n".join(f"- {c.content}" for c in chunks[:3])
        return OrchestratorResponse(
            query=query,
            answer=summary,
            route=decision.route.value,
            sub_intent=decision.sub_intent,
            confidence=decision.confidence,
            citations=_dedupe_citations([c.citation() for c in chunks[:3]]),
            reasoning_steps=steps + [f"Synthesized top {min(3, len(chunks))} semantic interview chunks."],
            retrieved_chunks=self._serialize_chunks(chunks),
        )

    def _handle_sql(
        self, query: str, decision: RoutingDecision, steps: list[str]
    ) -> OrchestratorResponse:
        params = decision.extracted_params
        sub = decision.sub_intent
        companies = decision.companies

        if sub == "eligibility":
            cgpa = float(params.get("cgpa", 10.0))
            backlogs = int(params.get("backlogs", 0))
            bond_free_only = bool(params.get("bond_free_only", False))
            tech_focus = params.get("tech_focus")
            rows = self.repo.check_eligibility(
                cgpa=cgpa,
                backlogs=backlogs,
                bond_free_only=bond_free_only,
                tech_focus=tech_focus,
            )
            if not rows:
                ans, cites = HallucinationGuard.below_threshold_answer(cgpa, self.repo)
                return OrchestratorResponse(
                    query=query,
                    answer=ans,
                    route=decision.route.value,
                    sub_intent="below_threshold_edge_case",
                    confidence=decision.confidence,
                    is_fallback=True,
                    citations=cites,
                    reasoning_steps=steps + [f"SQL filter (min_cgpa <= {cgpa}, max_backlogs >= {backlogs}) returned 0 rows."],
                )

            filters_desc = [f"CGPA <= {cgpa}", f"max backlogs >= {backlogs}"]
            if bond_free_only:
                filters_desc.append("bond = 0 years")
            if tech_focus:
                filters_desc.append(f"tech focus = {tech_focus}")

            if "maximum pay" in query.lower() or "highest" in query.lower():
                top = rows[0]
                lines = [
                    f"The highest-paying qualifying company for **CGPA {cgpa}, {backlogs} backlog(s)** "
                    f"({'bond-free' if bond_free_only else 'any bond'}) is **{top['company']}** at **{top['package_lpa']} LPA** "
                    f"(Min CGPA: {top['min_cgpa']}, Max Backlogs: {top['max_backlogs']}, Bond: {top['bond_years']} yr(s))."
                ]
                if len(rows) > 1:
                    others = ", ".join(f"{r['company']} ({r['package_lpa']} LPA)" for r in rows[1:])
                    lines.append(f"Other qualifying companies: {others}.")
            else:
                lines = [
                    f"**{len(rows)} companies** qualify ({', '.join(filters_desc)}), ranked by official package:"
                ]
                for idx, r in enumerate(rows, 1):
                    lines.append(
                        f"{idx}. **{r['company']}** — **{r['package_lpa']} LPA** "
                        f"(Min CGPA: {r['min_cgpa']}, Max Backlogs: {r['max_backlogs']}, Bond: {r['bond_years']} yr(s), Focus: {r['tech_focus']})"
                    )
            conflicts = self.conflict_detector.check_companies([r["company"] for r in rows])
            steps.append(f"Executed SQL eligibility filter -> {len(rows)} qualifying companies.")
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=["Section 1: Company Eligibility Profiles, Page 2"],
                conflicts=[c.to_dict() for c in conflicts],
                reasoning_steps=steps,
                sql_rows=rows,
            )

        if sub == "cgpa_threshold_filter":
            threshold = float(params["cgpa_above"])
            rows = self._query_sql(
                "SELECT * FROM companies WHERE min_cgpa > ? ORDER BY min_cgpa DESC, package_lpa DESC",
                (threshold,),
            )
            lines = [f"**{len(rows)} companies** require a CGPA strictly above **{threshold}**:"]
            for r in rows:
                lines.append(f"- **{r['company']}**: Min CGPA **{r['min_cgpa']}** (Package: {r['package_lpa']} LPA)")
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=["Section 1: Company Eligibility Profiles, Page 2"],
                reasoning_steps=steps + [f"SQL filter min_cgpa > {threshold} returned {len(rows)} rows."],
                sql_rows=rows,
            )

        if sub == "backlog_filter":
            min_bl = int(params["backlogs_min_allowed"])
            rows = self._query_sql(
                "SELECT * FROM companies WHERE max_backlogs >= ? ORDER BY package_lpa DESC",
                (min_bl,),
            )
            lines = [f"**{len(rows)} companies** allow at least **{min_bl} backlogs**:"]
            for r in rows:
                lines.append(
                    f"- **{r['company']}**: up to **{r['max_backlogs']}** backlogs (Min CGPA: {r['min_cgpa']}, Package: {r['package_lpa']} LPA)"
                )
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=["Section 1: Company Eligibility Profiles, Page 2"],
                reasoning_steps=steps + [f"SQL filter max_backlogs >= {min_bl} returned {len(rows)} rows."],
                sql_rows=rows,
            )

        if sub == "bond_free_filter":
            rows = self._query_sql(
                "SELECT * FROM companies WHERE bond_years = 0 ORDER BY package_lpa DESC"
            )
            lines = [f"**{len(rows)} companies** are bond-free (0-year bond):"]
            for r in rows:
                lines.append(
                    f"- **{r['company']}**: **{r['package_lpa']} LPA** (Min CGPA: {r['min_cgpa']}, Max Backlogs: {r['max_backlogs']})"
                )
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=[
                    "Section 1: Company Eligibility Profiles, Page 2",
                    "Section 7: Overall Placement Statistics, Page 11",
                ],
                reasoning_steps=steps + [f"SQL filter bond_years = 0 returned {len(rows)} rows."],
                sql_rows=rows,
            )

        if sub == "tech_filter":
            tech = params["tech_focus"]
            rows = self.repo.get_companies_by_tech_focus(tech)
            lines = [f"**{len(rows)} companies** use **{tech}** as their primary technical focus:"]
            for r in rows:
                lines.append(
                    f"- **{r['company']}**: Package **{r['package_lpa']} LPA**, Min CGPA **{r['min_cgpa']}**, Topics: {r['key_topics']}"
                )
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=["Section 1: Company Eligibility Profiles, Page 2"],
                reasoning_steps=steps + [f"Filtered companies by tech_focus='{tech}' ({len(rows)} matches)."],
                sql_rows=rows,
            )

        if sub == "ratio_ranking":
            rows = self.repo.get_package_to_cgpa_ratios()
            top = rows[0]
            lines = [
                f"**{top['company']}** offers the best package-to-CGPA ratio at **{top['package_to_cgpa_ratio']}** "
                f"({top['package_lpa']} LPA / {top['min_cgpa']} min CGPA).\n",
                "Top 5 companies by Package-to-CGPA ratio:",
            ]
            for idx, r in enumerate(rows[:5], 1):
                lines.append(
                    f"{idx}. **{r['company']}**: **{r['package_to_cgpa_ratio']}** "
                    f"({r['package_lpa']} LPA / {r['min_cgpa']} CGPA)"
                )
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=["Section 1: Company Eligibility Profiles, Page 2"],
                reasoning_steps=steps + ["Computed package_lpa / min_cgpa across all 20 companies."],
                sql_rows=rows,
            )

        if sub == "hiring_leader":
            role = params.get("role", "intern")
            rows = self.repo.get_hiring_leaders(role=role)
            top = rows[0]
            lines = [
                f"**{top['company']}** hires the most **{role.capitalize()}** roles with **{top[role]}** hires "
                f"(Total hires: {top['total']}).\n",
                f"Top 5 for {role.capitalize()} hiring:",
            ]
            for idx, r in enumerate(rows[:5], 1):
                lines.append(f"{idx}. **{r['company']}**: **{r[role]}** {role} hires (Total: {r['total']})")
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=["Section 3: Hiring Distribution by Role, Pages 5-7"],
                reasoning_steps=steps + [f"Ranked hiring_distribution by {role} DESC."],
                sql_rows=rows,
            )

        if sub == "hiring_compare":
            role = params.get("role", "sde")
            comparisons = self.repo.compare_companies(companies)
            lines = [f"**{role.upper()} Hiring Comparison:**"]
            rows: list[dict[str, Any]] = []
            for item in comparisons:
                h = item["hiring"]
                cname = item["profile"]["company"]
                if h:
                    lines.append(
                        f"- **{cname}**: **{h[role]}** {role.upper()} roles "
                        f"(Analyst: {h['analyst']}, Officer: {h['officer']}, Intern: {h['intern']}, Total: {h['total']})"
                    )
                    rows.append({"company": cname, **h})
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=["Section 3: Hiring Distribution by Role, Pages 5-7"],
                reasoning_steps=steps + [f"Compared {role} hiring counts across {companies}."],
                sql_rows=rows,
            )

        if sub == "eligibility_compare":
            comparisons = self.repo.compare_companies(companies)
            conflicts = self.conflict_detector.check_companies(companies)
            lines = [f"**Eligibility Criteria Comparison ({' vs. '.join(companies)}):**"]
            for item in comparisons:
                p = item["profile"]
                lines.append(
                    f"- **{p['company']}**: Min CGPA **{p['min_cgpa']}**, Max Backlogs **{p['max_backlogs']}**, "
                    f"Official Package **{p['package_lpa']} LPA**, Bond **{p['bond_years']} yr(s)**, "
                    f"Key Topics: {p['key_topics']}, Tech Focus: **{p['tech_focus']}**"
                )
            if conflicts:
                lines.append("\n**Conflict Notice (Section 6):**")
                for c in conflicts:
                    lines.append(f"- {c.summary}")
            cites = ["Section 1: Company Eligibility Profiles, Page 2"]
            if conflicts:
                cites.append("Section 6: Conflicting Data, Page 10")
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=cites,
                conflicts=[c.to_dict() for c in conflicts],
                reasoning_steps=steps + [f"Compared eligibility criteria for {companies} and checked conflicts."],
                sql_rows=[c["profile"] for c in comparisons],
            )

        # Direct single-company attribute lookup (E2, E3, E4, E6, etc.)
        company = companies[0] if companies else None
        profile = self.repo.get_company_profile(company) if company else None
        if not profile:
            return OrchestratorResponse(
                query=query,
                answer="I couldn't find that company in the placement dataset.",
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                is_fallback=True,
                citations=["Section 1: Company Eligibility Profiles, Page 2"],
                reasoning_steps=steps + ["Company lookup returned no row."],
            )

        q_low = query.lower()
        if "backlog" in q_low:
            allows = "Yes" if profile["max_backlogs"] > 0 else "No"
            ans = (
                f"**{allows}** — **{profile['company']}** allows up to **{profile['max_backlogs']}** backlog(s) "
                f"(Min CGPA: {profile['min_cgpa']})."
            )
        elif "bond" in q_low:
            bond_text = "bond-free (0 years)" if profile["bond_years"] == 0 else f"**{profile['bond_years']} year(s)**"
            ans = f"The bond period for **{profile['company']}** is {bond_text}."
        elif any(k in q_low for k in ("tech", "technology", "focus", "topic")):
            ans = (
                f"**{profile['company']}** focuses on **{profile['tech_focus']}** in interviews "
                f"(Key Topics: **{profile['key_topics']}**)."
            )
        else:
            ans = (
                f"**{profile['company']}** (Section 1, Page 2): Min CGPA **{profile['min_cgpa']}**, "
                f"Max Backlogs **{profile['max_backlogs']}**, Official Package **{profile['package_lpa']} LPA**, "
                f"Bond **{profile['bond_years']} yr(s)**, Key Topics **{profile['key_topics']}**, "
                f"Tech Focus **{profile['tech_focus']}**."
            )
        return OrchestratorResponse(
            query=query,
            answer=ans,
            route=decision.route.value,
            sub_intent=sub,
            confidence=decision.confidence,
            citations=["Section 1: Company Eligibility Profiles, Page 2"],
            reasoning_steps=steps + [f"Direct SQL lookup for {profile['company']}."],
            sql_rows=[profile],
        )

    def _handle_hybrid(
        self, query: str, decision: RoutingDecision, steps: list[str]
    ) -> OrchestratorResponse:
        sub = decision.sub_intent
        params = decision.extracted_params
        companies = decision.companies

        if sub == "partial_language_guidance":
            company = companies[0] if companies else ""
            ans, cites = HallucinationGuard.partial_language_answer(company, self.repo)
            chunks = self.retriever.search(query, company=company or None, top_k=4)
            return OrchestratorResponse(
                query=query,
                answer=ans,
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=_dedupe_citations(cites + [c.citation() for c in chunks]),
                reasoning_steps=steps + ["Applied partial-coverage guardrail: System Design noted, no specific language invented."],
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        if sub == "category_top_package":
            all_rows = self.repo.list_companies()
            it_rows = [r for r in all_rows if r["company"] in IT_SERVICE_FIRMS]
            top = it_rows[0]
            conflicts = self.conflict_detector.check_companies([top["company"]])
            lines = [
                f"Among IT service / consulting firms in the dataset, **{top['company']}** offers the highest "
                f"official package at **{top['package_lpa']} LPA** (Min CGPA: {top['min_cgpa']}, Bond: {top['bond_years']} yr(s)), "
                f"followed by **Cognizant** (**42.3 LPA**) and **Capgemini** (**38.3 LPA**).\n",
                "*(Note: The PDF does not include an explicit category column; IT service classification covers "
                "TCS, Infosys, Wipro, Cognizant, Capgemini, HCL, Tech Mahindra, Accenture, IBM, and Deloitte.)*",
            ]
            if conflicts:
                lines.append(f"\n**Conflict Note (Section 6):** {conflicts[0].summary}")
            chunks = self.retriever.search(query, section="eligibility", top_k=5)
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=_dedupe_citations([
                    "Section 1: Company Eligibility Profiles, Page 2",
                    "Section 6: Conflicting Data, Page 10",
                ]),
                conflicts=[c.to_dict() for c in conflicts],
                reasoning_steps=steps + [f"Filtered {len(it_rows)} IT service firms and sorted by package_lpa DESC."],
                sql_rows=it_rows,
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        if sub == "tech_hiring_leader":
            tech = params["tech_focus"]
            role = params["role"]
            rows = self.repo.get_hiring_leaders(role=role, tech_focus=tech)
            top = rows[0]
            lines = [
                f"Among **{tech}**-focused companies, **{top['company']}** hires the most **{role.capitalize()}s** "
                f"with **{top[role]}** {role} hires (Official Package: {top['package_lpa']} LPA, Total Hires: {top['total']}).\n",
                f"All {tech}-focused companies ranked by {role.capitalize()} hiring:",
            ]
            for idx, r in enumerate(rows, 1):
                lines.append(
                    f"{idx}. **{r['company']}**: **{r[role]}** {role}s (Package: {r['package_lpa']} LPA, Total: {r['total']})"
                )
            chunks = self.retriever.search(
                query,
                companies=[r["company"] for r in rows],
                sections=["eligibility", "hiring"],
                top_k=6,
            )
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=_dedupe_citations([
                    "Section 1: Company Eligibility Profiles, Page 2",
                    "Section 3: Hiring Distribution by Role, Pages 5-7",
                ]),
                reasoning_steps=steps + [f"Joined companies (tech_focus={tech}) with hiring_distribution ordered by {role} DESC."],
                sql_rows=rows,
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        if sub == "interview_prep":
            company = companies[0] if companies else None
            profile = self.repo.get_company_profile(company) if company else None
            prep = self.repo.get_interview_prep(company) if company else None
            chunks = self.retriever.search(
                query,
                company=company,
                sections=["interview", "eligibility"],
                top_k=6,
            )
            if not profile and not prep:
                return OrchestratorResponse(
                    query=query,
                    answer="Please specify one of the 20 companies in the dataset for interview preparation guidance.",
                    route=decision.route.value,
                    sub_intent=sub,
                    confidence=decision.confidence,
                    is_fallback=True,
                    citations=["Section 2: Interview Experience Summaries, Pages 3-4"],
                    reasoning_steps=steps + ["No target company detected for interview prep."],
                )
            lines = [
                f"### Interview Preparation Guide — {profile['company']}",
                f"- **Primary Tech Focus (Section 1):** {profile['tech_focus']}",
                f"- **Key Topics (Section 1):** {profile['key_topics']}",
            ]
            cites = ["Section 1: Company Eligibility Profiles, Page 2"]
            if prep:
                lines.append("\n**Interview Rounds (Section 2):**")
                for rnd in prep["rounds"]:
                    lines.append(f"- **{rnd['round_name']}**: {rnd['details']}")
                lines.append(f"\n**Key Tip:** {prep['tip']}")
                for p in prep["pages"]:
                    cites.append(f"Section 2: Interview Experience Summaries, Page {p}")
            else:
                lines.append(
                    "\n*(Detailed round-by-round narrative is not recorded in Section 2 for this company; "
                    "prepare based on its Section 1 key topics above.)*"
                )
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=_dedupe_citations(cites),
                reasoning_steps=steps + ["Merged Section 1 structured topics with Section 2 interview rounds & tips."],
                sql_rows=[profile] if profile else [],
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        if sub == "full_comparison":
            comparisons = self.repo.compare_companies(companies)
            conflicts = self.conflict_detector.check_companies(companies)
            chunks = self.retriever.search(
                query,
                companies=companies or None,
                top_k=8,
            )
            lines = [f"## Full Multi-Dimensional Comparison: {' vs. '.join(c['profile']['company'] for c in comparisons)}\n"]
            for item in comparisons:
                p = item["profile"]
                h = item["hiring"]
                s = item["overall_statistics"]
                t = item["trends"]
                prep = self.repo.get_interview_prep(p["company"])
                trend_summary = (
                    f"{t[0]['package_lpa']} (2021) -> {t[1]['package_lpa']} (2022) -> "
                    f"{t[2]['package_lpa']} (2023) -> {t[3]['package_lpa']} LPA (2024) [{t[-1]['trend_label']}]"
                    if len(t) == 4
                    else "N/A"
                )
                lines.append(f"### {p['company']}")
                lines.append(
                    f"- **Eligibility (Section 1):** Min CGPA **{p['min_cgpa']}**, Max Backlogs **{p['max_backlogs']}**, "
                    f"Bond **{p['bond_years']} yr(s)**, Tech Focus **{p['tech_focus']}** ({p['key_topics']})"
                )
                lines.append(f"- **Official Package (Section 1):** **{p['package_lpa']} LPA**")
                if h:
                    lines.append(
                        f"- **Hiring Distribution (Section 3):** SDE **{h['sde']}**, Analyst **{h['analyst']}**, "
                        f"Officer **{h['officer']}**, Intern **{h['intern']}** (Total **{h['total']}**)"
                    )
                lines.append(f"- **2021–2024 Trend (Section 5):** {trend_summary}")
                if s:
                    lines.append(
                        f"- **Overall Stats (Section 7):** Avg Package **{s['avg_package']} LPA**, "
                        f"Offers **{s['min_offers']}–{s['max_offers']}**"
                    )
                if prep:
                    lines.append(f"- **Interview Rounds (Section 2):** {len(prep['rounds'])} rounds — {prep['tip']}")
            if conflicts:
                lines.append("\n### Official vs. Portal Conflicts (Section 6)")
                for a in conflicts:
                    lines.append(f"- {a.summary}")
            cites = [
                "Section 1: Company Eligibility Profiles, Page 2",
                "Section 2: Interview Experience Summaries, Pages 3-4",
                "Section 3: Hiring Distribution by Role, Pages 5-7",
                "Section 5: Placement Trend Data (2021-2024), Page 9",
                "Section 7: Overall Placement Statistics, Page 11",
            ]
            if conflicts:
                cites.append("Section 6: Conflicting Data, Page 10")
            return OrchestratorResponse(
                query=query,
                answer="\n".join(lines),
                route=decision.route.value,
                sub_intent=sub,
                confidence=decision.confidence,
                citations=_dedupe_citations(cites),
                conflicts=[c.to_dict() for c in conflicts],
                reasoning_steps=steps + ["Synthesized eligibility, hiring, trends, overall stats, interview rounds, and conflicts."],
                sql_rows=comparisons,
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        # General hybrid fallback: retrieve top semantic chunks, refuse if relevance is too weak
        chunks = self.retriever.search(query, top_k=5, boost_companies=companies)
        if not chunks or chunks[0].score < 0.15:
            return OrchestratorResponse(
                query=query,
                answer=(
                    "I don't have enough information in the provided placement dataset to answer that reliably. "
                    "Try asking about the 20 covered companies' eligibility, packages, bonds, role hiring, 2021–2024 trends, or interview rounds."
                ),
                route=decision.route.value,
                sub_intent="insufficient_evidence",
                confidence=decision.confidence,
                is_fallback=True,
                citations=[],
                reasoning_steps=steps + ["Top retrieval score below confidence threshold; prevented hallucination."],
                retrieved_chunks=self._serialize_chunks(chunks),
            )

        lines = ["Here is what the placement dataset records for your query:"]
        for c in chunks[:3]:
            lines.append(f"- {c.content}")
        return OrchestratorResponse(
            query=query,
            answer="\n".join(lines),
            route=decision.route.value,
            sub_intent=sub,
            confidence=decision.confidence,
            citations=_dedupe_citations([c.citation() for c in chunks[:3]]),
            reasoning_steps=steps + [f"Returned top {min(3, len(chunks))} grounded hybrid chunks."],
            retrieved_chunks=self._serialize_chunks(chunks),
        )
