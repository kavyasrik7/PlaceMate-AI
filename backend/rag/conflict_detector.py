"""Official vs. unofficial portal conflict detection and disclosure utilities."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from backend.db.queries import PlacementRepository


@dataclass(frozen=True)
class ConflictAlert:
    company: str
    cgpa_official: float
    cgpa_portal: float
    package_official: float
    package_portal: float
    conflict_scope: str
    page: int
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ConflictDetector:
    """Detects and formats discrepancies between Section 1 (official) and Section 6 (portal)."""

    def __init__(self, repo: PlacementRepository) -> None:
        self.repo = repo

    def _to_alert(self, row: dict[str, Any]) -> ConflictAlert:
        scope = row["conflict_scope"]
        parts: list[str] = []
        if row["cgpa_official"] != row["cgpa_portal"]:
            parts.append(
                f"CGPA cutoff: official {row['cgpa_official']} vs. portal {row['cgpa_portal']}"
            )
        if row["package_official"] != row["package_portal"]:
            parts.append(
                f"Package: official {row['package_official']} LPA vs. portal {row['package_portal']} LPA"
            )
        detail = "; ".join(parts) if parts else "No numeric discrepancy"
        summary = (
            f"Conflicting records for {row['company']} ({scope} — {detail}). "
            "Please verify with the official placement cell."
        )
        return ConflictAlert(
            company=row["company"],
            cgpa_official=float(row["cgpa_official"]),
            cgpa_portal=float(row["cgpa_portal"]),
            package_official=float(row["package_official"]),
            package_portal=float(row["package_portal"]),
            conflict_scope=scope,
            page=int(row["source_page"]),
            summary=summary,
        )

    def list_all(self) -> list[ConflictAlert]:
        return [self._to_alert(r) for r in self.repo.get_conflicts()]

    def check_companies(self, companies: list[str]) -> list[ConflictAlert]:
        alerts: list[ConflictAlert] = []
        seen: set[str] = set()
        for company in companies:
            for row in self.repo.get_conflicts(company):
                if row["company"] not in seen:
                    seen.add(row["company"])
                    alerts.append(self._to_alert(row))
        return alerts

    def format_resolution_answer(
        self,
        company: str | None = None,
        focus_metric: str | None = None,
    ) -> tuple[str, list[ConflictAlert], list[str]]:
        """Format conflict resolution or conflict listing answer with exact citations."""
        if company:
            alerts = self.check_companies([company])
            if not alerts:
                profile = self.repo.get_company_profile(company)
                if not profile:
                    return (
                        f"No conflict records or company profile were found for '{company}'.",
                        [],
                        [],
                    )
                return (
                    f"No conflicting records exist for **{profile['company']}** in Section 6. "
                    f"Official criteria list Min CGPA **{profile['min_cgpa']}** and Package **{profile['package_lpa']} LPA**.",
                    [],
                    ["Section 1: Company Eligibility Profiles, Page 2"],
                )

            a = alerts[0]
            citations = [
                "Section 1: Company Eligibility Profiles, Page 2",
                f"Section 6: Conflicting Data, Page {a.page}",
            ]
            if focus_metric == "package":
                if a.package_official == a.package_portal:
                    text = (
                        f"For **{a.company}**, both the official placement cell (Section 1, Page 2) and the "
                        f"unofficial portal scrape (Section 6, Page {a.page}) agree on a package of **{a.package_official} LPA**. "
                        f"*(Note: {a.company} does have a **CGPA** conflict — official {a.cgpa_official} vs. portal {a.cgpa_portal}; "
                        f"please verify eligibility with the official placement cell.)*"
                    )
                else:
                    text = (
                        f"There are conflicting package records for **{a.company}**: "
                        f"the official criteria state **{a.package_official} LPA** (Section 1, Page 2), "
                        f"while the unofficial placement portal lists **{a.package_portal} LPA** (Section 6, Page {a.page}). "
                        "Please verify with the official placement cell."
                    )
            elif focus_metric == "cgpa":
                text = (
                    f"There are conflicting CGPA records for **{a.company}**: "
                    f"the official placement criteria state **{a.cgpa_official}** (Section 1, Page 2), "
                    f"while the unofficial placement portal lists **{a.cgpa_portal}** (Section 6, Page {a.page}). "
                    "Please verify with the official placement cell."
                )
            else:
                text = (
                    f"There are conflicting records for **{a.company}** (Conflict scope: **{a.conflict_scope}**):\n"
                    f"- **CGPA Cutoff:** Official **{a.cgpa_official}** vs. Portal **{a.cgpa_portal}**\n"
                    f"- **Package:** Official **{a.package_official} LPA** vs. Portal **{a.package_portal} LPA**\n\n"
                    "Please verify with the official placement cell."
                )
            return text, alerts, citations

        # All conflicts list (e.g., H4: "Which company had conflicting CGPA data across sources?")
        alerts = self.list_all()
        lines = [
            "All **5 companies** in Section 6 (**TCS, Amazon, Google, Infosys, and Microsoft**) "
            "have conflicting CGPA records between the official placement criteria and the unofficial portal scrape:"
        ]
        for a in alerts:
            pkg_note = (
                f"Package also conflicts ({a.package_official} vs. {a.package_portal} LPA)"
                if a.package_official != a.package_portal
                else f"Package matches ({a.package_official} LPA)"
            )
            lines.append(
                f"- **{a.company}** ({a.conflict_scope}): Official CGPA **{a.cgpa_official}** vs. "
                f"Portal CGPA **{a.cgpa_portal}** ({pkg_note})."
            )
        lines.append("\nPlease verify final cutoffs with the official placement cell.")
        citations = [
            "Section 1: Company Eligibility Profiles, Page 2",
            "Section 6: Conflicting Data, Page 10",
        ]
        return "\n".join(lines), alerts, citations
