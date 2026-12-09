"""Intelligent Query Router for PlaceMate AI Hybrid RAG."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class RouteType(str, Enum):
    SQL_ONLY = "SQL_ONLY"
    VECTOR_ONLY = "VECTOR_ONLY"
    HYBRID = "HYBRID"
    CONFLICT_CHECK = "CONFLICT_CHECK"
    TEMPORAL = "TEMPORAL"
    OUT_OF_CORPUS = "OUT_OF_CORPUS"
    SUBJECTIVE = "SUBJECTIVE"


KNOWN_COMPANIES = [
    "Tech Mahindra",
    "Samsung R&D",
    "TCS",
    "Infosys",
    "Deloitte",
    "Accenture",
    "Amazon",
    "Flipkart",
    "Google",
    "Microsoft",
    "Wipro",
    "Cognizant",
    "Capgemini",
    "IBM",
    "Adobe",
    "Oracle",
    "SAP",
    "HCL",
    "Qualcomm",
    "Intel",
]

CONFLICT_COMPANIES = {"TCS", "Amazon", "Google", "Infosys", "Microsoft"}

TECH_FOCUS_KEYWORDS = {
    "python": "Python",
    "java": "Java",
    "c++": "C++",
    "cpp": "C++",
    "cloud": "Cloud",
    "system design": "System Design",
}

IT_SERVICE_KEYWORDS = ("it service", "service firm", "service firms", "service companies", "it services")

OUT_OF_CORPUS_PATTERNS = [
    (r"\b(stock\s*price|share\s*price|market\s*cap|nse|bse|nasdaq)\b", "real_time_market"),
    (r"\b(work[\s-]*from[\s-]*home|wfh|remote\s*work|work\s*mode|hybrid\s*work)\b", "work_mode"),
    (r"\b(campus\s*visit|visit\s*date|exact\s*date.*visit|when\s+will\s+.+\s+visit)\b", "visit_date"),
    (r"\b(svecw)\b.*\b(placed|students|visit|date|last\s*year)\b|\b(placed|students|visit|date)\b.*\b(svecw)\b", "institution_specific"),
    (r"\b(in\s+the\s+world|worldwide|globally|highest\s+in\s+the\s+world)\b", "scope_boundary"),
]

SUBJECTIVE_PATTERNS = [
    r"\bwhich\s+(company\s+)?is\s+better\b",
    r"\bshould\s+i\s+(join|choose|pick|prefer)\b",
    r"\bbetter\s+for\s+my\s+career\b",
]


@dataclass
class RoutingDecision:
    route: RouteType
    sub_intent: str
    confidence: float
    reason: str
    companies: list[str] = field(default_factory=list)
    sections: list[str] = field(default_factory=list)
    conflict_check: bool = False
    extracted_params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["route"] = self.route.value
        return data


def extract_companies(query: str) -> list[str]:
    """Detect canonical company names in query text, handling 'Samsung R&D;' alias."""
    normalized_q = query.replace("Samsung R&D;", "Samsung R&D").replace("samsung r&d;", "samsung r&d")
    found: list[tuple[int, str]] = []
    for company in KNOWN_COMPANIES:
        if company == "Samsung R&D":
            pattern = r"\bsamsung\s*r\s*&\s*d\b|\bsamsung\b"
        else:
            pattern = rf"\b{re.escape(company)}\b"
        match = re.search(pattern, normalized_q, flags=re.IGNORECASE)
        if match:
            found.append((match.start(), company))
    found.sort(key=lambda item: item[0])
    return [c for _, c in found]


def extract_params(query: str) -> dict[str, Any]:
    """Extract structured query constraints such as CGPA, backlogs, bond, tech focus, role, years."""
    q_low = query.lower()
    params: dict[str, Any] = {}

    # CGPA extraction (distinguish "above 8.0" / "require a CGPA above 8.0" from student CGPA "7.0" / "8.0+")
    above_match = re.search(
        r"(?:cgpa\s*(?:above|greater\s*than|>|more\s*than)\s*)(\d+(?:\.\d+)?)",
        q_low,
    )
    if above_match:
        params["cgpa_above"] = float(above_match.group(1))
    else:
        cgpa_match = re.search(
            r"(?:cgpa\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\+?)|(?:(\d+(?:\.\d+)?)\+?\s*cgpa)",
            q_low,
        )
        if cgpa_match:
            val = cgpa_match.group(1) or cgpa_match.group(2)
            params["cgpa"] = float(val)

    # Backlog extraction
    if re.search(r"\b(zero\s*backlogs?|no\s*backlogs?|0\s*backlogs?)\b", q_low):
        params["backlogs"] = 0
    else:
        at_least_bl = re.search(
            r"(?:allow(?:s|ing)?\s*(?:at\s*least|>=?)\s*(\d+)\s*backlogs?)",
            q_low,
        )
        if at_least_bl:
            params["backlogs_min_allowed"] = int(at_least_bl.group(1))
        else:
            bl_match = re.search(r"(\d+)\s*backlogs?", q_low)
            if bl_match:
                params["backlogs"] = int(bl_match.group(1))

    # Bond-free preference
    if re.search(r"\b(bond[\s-]*free|no\s*bond|zero[\s-]*bond)\b", q_low):
        params["bond_free_only"] = True

    # Tech focus
    for kw, canonical in TECH_FOCUS_KEYWORDS.items():
        if kw == "c++":
            if "c++" in q_low or re.search(r"\bcpp\b", q_low):
                params["tech_focus"] = canonical
                break
        elif re.search(rf"\b{re.escape(kw)}\b", q_low):
            params["tech_focus"] = canonical
            break

    # Hiring roles
    for role in ("sde", "analyst", "officer", "intern"):
        if re.search(rf"\b{role}s?\b", q_low):
            params["role"] = role
            break

    # Years
    years = sorted({int(y) for y in re.findall(r"\b(202[1-4])\b", q_low)})
    if years:
        params["years"] = years

    if any(kw in q_low for kw in IT_SERVICE_KEYWORDS):
        params["category"] = "IT service firms"

    if re.search(r"\b(maximum\s*pay|highest[\s-]*paying|rank.*by\s*package|highest\s*package)\b", q_low):
        params["sort_by"] = "package_desc"

    return params


class QueryRouter:
    """Routes placement queries to SQL, Vector, Hybrid, Conflict, Temporal, or Guardrail paths."""

    def route(self, query: str) -> RoutingDecision:
        q_clean = query.strip()
        q_low = q_clean.lower()
        companies = extract_companies(q_clean)
        params = extract_params(q_clean)

        # 1. Out-of-corpus and scope-boundary checks
        for pattern, sub_reason in OUT_OF_CORPUS_PATTERNS:
            if re.search(pattern, q_low):
                return RoutingDecision(
                    route=RouteType.OUT_OF_CORPUS,
                    sub_intent=sub_reason,
                    confidence=0.97,
                    reason=f"Detected out-of-corpus / scope-boundary signal ({sub_reason}).",
                    companies=companies,
                    sections=[],
                    conflict_check=False,
                    extracted_params=params,
                )

        # 2. Subjective / opinion comparison check
        if any(re.search(pat, q_low) for pat in SUBJECTIVE_PATTERNS):
            return RoutingDecision(
                route=RouteType.SUBJECTIVE,
                sub_intent="subjective_comparison",
                confidence=0.95,
                reason="Subjective career comparison requires profile caveat + objective multi-table comparison.",
                companies=companies,
                sections=["eligibility", "hiring", "trend", "interview", "statistics"],
                conflict_check=any(c in CONFLICT_COMPANIES for c in companies),
                extracted_params=params,
            )

        # 3. Explicit conflict detection / resolution queries
        if re.search(r"\b(conflict|conflicting|across\s*sources|discrepanc|portal)\b", q_low) or re.search(
            r"\b(\d+\.\d+)\s+or\s+(\d+\.\d+)\b", q_low
        ):
            sub = "conflict_resolve" if companies else "conflict_list"
            return RoutingDecision(
                route=RouteType.CONFLICT_CHECK,
                sub_intent=sub,
                confidence=0.96,
                reason="Query explicitly asks about conflicting records or competing official/portal values.",
                companies=companies,
                sections=["conflict", "eligibility"],
                conflict_check=True,
                extracted_params=params,
            )

        # 4. Multi-dimensional full comparison (e.g., H7) -> HYBRID
        is_compare = bool(re.search(r"\b(compare|versus|vs\.?)\b", q_low))
        mentions_multiple_dims = (
            sum(
                [
                    "eligib" in q_low or "cgpa" in q_low or "bond" in q_low,
                    "package" in q_low or "pay" in q_low,
                    "hiring" in q_low or "role" in q_low or "sde" in q_low or "intern" in q_low,
                    "trend" in q_low or "growth" in q_low,
                    "interview" in q_low,
                ]
            )
            >= 2
        )
        if is_compare and (mentions_multiple_dims or "all dimensions" in q_low):
            return RoutingDecision(
                route=RouteType.HYBRID,
                sub_intent="full_comparison",
                confidence=0.95,
                reason="Multi-dimensional comparison spans structured tables, hiring data, trends, and interview context.",
                companies=companies,
                sections=["eligibility", "hiring", "trend", "statistics", "interview", "conflict"],
                conflict_check=any(c in CONFLICT_COMPANIES for c in companies),
                extracted_params=params,
            )

        # 5. Temporal queries (trends, growth 2021-2024)
        if params.get("years") or re.search(r"\b(grew|growth|trend|increase|decrease|from\s+2021)\b", q_low):
            return RoutingDecision(
                route=RouteType.TEMPORAL,
                sub_intent="growth_ranking" if re.search(r"\b(most|largest|highest|grew|growth)\b", q_low) else "trend_lookup",
                confidence=0.94,
                reason="Time-indexed placement trend query across 2021-2024.",
                companies=companies,
                sections=["trend"],
                conflict_check=False,
                extracted_params=params,
            )

        # 6. Partial programming language question (e.g. A6: "What programming language should I learn for TCS?")
        if re.search(r"\bprogramming\s+language\b", q_low) and re.search(r"\b(learn|prepare|study)\b", q_low):
            return RoutingDecision(
                route=RouteType.HYBRID,
                sub_intent="partial_language_guidance",
                confidence=0.92,
                reason="Combines structured tech_focus check with interview text to verify whether a specific language is stated.",
                companies=companies,
                sections=["eligibility", "interview"],
                conflict_check=False,
                extracted_params=params,
            )

        # 7. Single-company CGPA or Package lookup on a known conflicting company -> CONFLICT_CHECK
        asks_cgpa_or_package = bool(re.search(r"\b(cgpa|cutoff|package|ctc|salary|lpa|pay)\b", q_low))
        is_eligibility_student_query = "cgpa" in params or "backlogs" in params
        if (
            len(companies) == 1
            and companies[0] in CONFLICT_COMPANIES
            and asks_cgpa_or_package
            and not is_eligibility_student_query
            and not params.get("role")
        ):
            sub = "conflict_cgpa_lookup" if re.search(r"\b(cgpa|cutoff)\b", q_low) else "conflict_package_lookup"
            return RoutingDecision(
                route=RouteType.CONFLICT_CHECK,
                sub_intent=sub,
                confidence=0.93,
                reason=(
                    f"{companies[0]} has recorded discrepancies between official criteria and portal scrape; "
                    "routing to conflict-aware lookup."
                ),
                companies=companies,
                sections=["conflict", "eligibility"],
                conflict_check=True,
                extracted_params=params,
            )

        # 8. Hybrid queries: category + sort (M3), tech + hiring join (H2), interview prep synthesis (M8)
        if params.get("category") == "IT service firms":
            return RoutingDecision(
                route=RouteType.HYBRID,
                sub_intent="category_top_package",
                confidence=0.91,
                reason="Combines category semantics ('IT service firms') with SQL package sorting.",
                companies=companies,
                sections=["eligibility", "statistics"],
                conflict_check=True,
                extracted_params=params,
            )

        if params.get("tech_focus") and params.get("role"):
            return RoutingDecision(
                route=RouteType.HYBRID,
                sub_intent="tech_hiring_leader",
                confidence=0.94,
                reason="Cross-section join between tech_focus (Section 1) and role hiring counts (Section 3).",
                companies=companies,
                sections=["eligibility", "hiring"],
                conflict_check=False,
                extracted_params=params,
            )

        if re.search(r"\b(topics?\s+should\s+i\s+prepare|prepare\s+for|preparation|interview\s+tips?)\b", q_low):
            return RoutingDecision(
                route=RouteType.HYBRID,
                sub_intent="interview_prep",
                confidence=0.92,
                reason="Synthesizes structured key_topics/tech_focus (Section 1) with interview rounds & tips (Section 2).",
                companies=companies,
                sections=["interview", "eligibility"],
                conflict_check=False,
                extracted_params=params,
            )

        # 9. Pure interview text retrieval (E7, E8) -> VECTOR_ONLY
        if re.search(r"\b(rounds?|interview\s+experience|programming\s+language\s+is\s+tested|tested\s+at)\b", q_low):
            return RoutingDecision(
                route=RouteType.VECTOR_ONLY,
                sub_intent="interview_rounds" if "round" in q_low else "interview_language",
                confidence=0.91,
                reason="Qualitative interview structure / round details reside in Section 2 text chunks.",
                companies=companies,
                sections=["interview"],
                conflict_check=False,
                extracted_params=params,
            )

        # 10. Structured SQL queries (eligibility, ratios, thresholds, hiring leaders, comparisons, single lookups)
        if "ratio" in q_low or "package-to-cgpa" in q_low:
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="ratio_ranking",
                confidence=0.96,
                reason="Computed numeric aggregation (package / min_cgpa) over structured table.",
                companies=companies,
                sections=["eligibility"],
                conflict_check=False,
                extracted_params=params,
            )

        if is_eligibility_student_query:
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="eligibility",
                confidence=0.95,
                reason="Deterministic CGPA/backlog/bond filtering over companies table.",
                companies=companies,
                sections=["eligibility"],
                conflict_check=False,
                extracted_params=params,
            )

        if "cgpa_above" in params:
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="cgpa_threshold_filter",
                confidence=0.95,
                reason="Threshold filter over min_cgpa column.",
                companies=companies,
                sections=["eligibility"],
                conflict_check=False,
                extracted_params=params,
            )

        if "backlogs_min_allowed" in params:
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="backlog_filter",
                confidence=0.95,
                reason="Multi-row filter over max_backlogs column.",
                companies=companies,
                sections=["eligibility"],
                conflict_check=False,
                extracted_params=params,
            )

        if params.get("bond_free_only"):
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="bond_free_filter",
                confidence=0.95,
                reason="Boolean filter over bond_years = 0.",
                companies=companies,
                sections=["eligibility", "statistics"],
                conflict_check=False,
                extracted_params=params,
            )

        if params.get("role"):
            sub = "hiring_compare" if is_compare or len(companies) >= 2 else "hiring_leader"
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent=sub,
                confidence=0.94,
                reason="Role-based hiring count lookup/aggregation from hiring_distribution table.",
                companies=companies,
                sections=["hiring"],
                conflict_check=False,
                extracted_params=params,
            )

        if is_compare and len(companies) >= 2:
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="eligibility_compare",
                confidence=0.93,
                reason="Multi-attribute structured comparison across companies table.",
                companies=companies,
                sections=["eligibility"],
                conflict_check=any(c in CONFLICT_COMPANIES for c in companies),
                extracted_params=params,
            )

        if params.get("tech_focus") and not companies:
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="tech_filter",
                confidence=0.94,
                reason="Column filter on tech_focus.",
                companies=[],
                sections=["eligibility"],
                conflict_check=False,
                extracted_params=params,
            )

        if companies:
            return RoutingDecision(
                route=RouteType.SQL_ONLY,
                sub_intent="attribute_lookup",
                confidence=0.89,
                reason="Direct company attribute lookup from structured table.",
                companies=companies,
                sections=["eligibility"],
                conflict_check=any(c in CONFLICT_COMPANIES for c in companies) and asks_cgpa_or_package,
                extracted_params=params,
            )

        # Fallback to HYBRID semantic + structured search for general queries
        return RoutingDecision(
            route=RouteType.HYBRID,
            sub_intent="general_hybrid",
            confidence=0.70,
            reason="General placement query routed to hybrid retrieval + structured context.",
            companies=companies,
            sections=["eligibility", "interview", "hiring", "statistics"],
            conflict_check=False,
            extracted_params=params,
        )
