"""Structured SQL query layer for deterministic filtering, comparison, and analytics."""

from __future__ import annotations

from contextlib import closing
from pathlib import Path
from typing import Any

from backend.config import DB_PATH
from backend.db.schema import get_connection

ALLOWED_HIRING_ROLES = {"sde", "analyst", "officer", "intern", "total"}


def normalize_company_name(name: str) -> str:
    """Normalize user/PDF company names (e.g. 'Samsung R&D;' -> 'Samsung R&D')."""
    cleaned = name.strip().rstrip(";")
    return cleaned


class PlacementRepository:
    """Read-only structured query repository backed by SQLite."""

    def __init__(self, db_path: Path | str = DB_PATH) -> None:
        self.db_path = Path(db_path)

    def _connect(self):
        return closing(get_connection(self.db_path))

    def list_companies(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM companies ORDER BY package_lpa DESC, company ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_company_profile(self, company: str) -> dict[str, Any] | None:
        target = normalize_company_name(company)
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM companies
                WHERE LOWER(company) = LOWER(?) OR LOWER(raw_name) = LOWER(?)
                """,
                (target, company.strip()),
            ).fetchone()
            return dict(row) if row else None

    def check_eligibility(
        self,
        cgpa: float,
        backlogs: int,
        bond_free_only: bool = False,
        tech_focus: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return companies satisfying CGPA, backlog, optional bond-free, and tech filters."""
        clauses = ["min_cgpa <= ?", "max_backlogs >= ?"]
        params: list[Any] = [cgpa, backlogs]
        if bond_free_only:
            clauses.append("bond_years = 0")
        if tech_focus:
            clauses.append("LOWER(tech_focus) = LOWER(?)")
            params.append(tech_focus.strip())

        sql = f"""
            SELECT * FROM companies
            WHERE {' AND '.join(clauses)}
            ORDER BY package_lpa DESC, min_cgpa ASC
        """
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def get_companies_by_tech_focus(self, tech_focus: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM companies
                WHERE LOWER(tech_focus) = LOWER(?)
                ORDER BY package_lpa DESC
                """,
                (tech_focus.strip(),),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_hiring_leaders(
        self,
        role: str = "intern",
        tech_focus: str | None = None,
    ) -> list[dict[str, Any]]:
        role_key = role.strip().lower()
        if role_key not in ALLOWED_HIRING_ROLES:
            raise ValueError(f"Unsupported role '{role}'. Must be one of {sorted(ALLOWED_HIRING_ROLES)}.")

        sql = f"""
            SELECT h.*, c.tech_focus, c.package_lpa, c.min_cgpa, c.bond_years
            FROM hiring_distribution h
            JOIN companies c ON c.company = h.company
        """
        params: list[Any] = []
        if tech_focus:
            sql += " WHERE LOWER(c.tech_focus) = LOWER(?)"
            params.append(tech_focus.strip())
        sql += f" ORDER BY h.{role_key} DESC, c.package_lpa DESC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def get_package_growth_ranking(
        self, start_year: int = 2021, end_year: int = 2024
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    t1.company,
                    t1.package_lpa AS start_package,
                    t2.package_lpa AS end_package,
                    ROUND(t2.package_lpa - t1.package_lpa, 2) AS absolute_growth,
                    ROUND(((t2.package_lpa - t1.package_lpa) / t1.package_lpa) * 100.0, 2) AS pct_growth,
                    t2.trend_label
                FROM placement_trends t1
                JOIN placement_trends t2
                  ON t1.company = t2.company
                WHERE t1.year = ? AND t2.year = ?
                ORDER BY absolute_growth DESC
                """,
                (start_year, end_year),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_conflicts(self, company: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if company:
                target = normalize_company_name(company)
                rows = conn.execute(
                    "SELECT * FROM conflicting_records WHERE LOWER(company) = LOWER(?)",
                    (target,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM conflicting_records ORDER BY company ASC"
                ).fetchall()
            return [dict(r) for r in rows]

    def get_interview_prep(self, company: str) -> dict[str, Any] | None:
        target = normalize_company_name(company)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM interview_experiences
                WHERE LOWER(company) = LOWER(?)
                ORDER BY round_number ASC
                """,
                (target,),
            ).fetchall()
            if not rows:
                return None
            first = dict(rows[0])
            return {
                "company": first["company"],
                "technical_focus": first["technical_focus"],
                "tip": first["tip"],
                "section": first["source_section"],
                "pages": sorted({r["source_page"] for r in rows}),
                "rounds": [
                    {
                        "round_number": r["round_number"],
                        "round_name": r["round_name"],
                        "details": r["details"],
                        "page": r["source_page"],
                    }
                    for r in rows
                ],
            }

    def get_package_to_cgpa_ratios(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    company,
                    package_lpa,
                    min_cgpa,
                    ROUND(package_lpa / min_cgpa, 4) AS package_to_cgpa_ratio
                FROM companies
                ORDER BY package_to_cgpa_ratio DESC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def compare_companies(self, companies: list[str]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        with self._connect() as conn:
            for raw in companies:
                target = normalize_company_name(raw)
                profile = conn.execute(
                    "SELECT * FROM companies WHERE LOWER(company) = LOWER(?)",
                    (target,),
                ).fetchone()
                if not profile:
                    continue
                cname = profile["company"]
                hiring = conn.execute(
                    "SELECT sde, analyst, officer, intern, total FROM hiring_distribution WHERE company = ?",
                    (cname,),
                ).fetchone()
                stats = conn.execute(
                    "SELECT avg_package, max_offers, min_offers, avg_cgpa_cutoff, bond_free FROM overall_statistics WHERE company = ?",
                    (cname,),
                ).fetchone()
                trends = conn.execute(
                    "SELECT year, package_lpa, trend_label FROM placement_trends WHERE company = ? ORDER BY year ASC",
                    (cname,),
                ).fetchall()
                conflict = conn.execute(
                    "SELECT * FROM conflicting_records WHERE company = ?",
                    (cname,),
                ).fetchone()
                results.append(
                    {
                        "profile": dict(profile),
                        "hiring": dict(hiring) if hiring else None,
                        "overall_statistics": dict(stats) if stats else None,
                        "trends": [dict(t) for t in trends],
                        "conflict": dict(conflict) if conflict else None,
                    }
                )
        return results

    def get_analytics_bundle(self) -> dict[str, Any]:
        """Return structured analytics datasets for dashboard charts and KPIs."""
        with self._connect() as conn:
            companies = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM companies ORDER BY package_lpa DESC, company ASC"
                ).fetchall()
            ]
            hiring = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM hiring_distribution ORDER BY total DESC, company ASC"
                ).fetchall()
            ]
            trends = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM placement_trends ORDER BY company ASC, year ASC"
                ).fetchall()
            ]
            overall_stats = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM overall_statistics ORDER BY avg_package DESC, company ASC"
                ).fetchall()
            ]
            conflicts = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM conflicting_records ORDER BY company ASC"
                ).fetchall()
            ]
        return {
            "companies": companies,
            "hiring_distribution": hiring,
            "placement_trends": trends,
            "overall_statistics": overall_stats,
            "conflicts": conflicts,
            "growth_rankings": self.get_package_growth_ranking(2021, 2024),
            "package_to_cgpa_ratios": self.get_package_to_cgpa_ratios(),
        }
