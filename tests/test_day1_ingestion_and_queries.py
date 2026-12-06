"""Day 1 verification tests for ingestion, deduplication, chunking, and SQL queries."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backend.db.queries import PlacementRepository
from backend.db.schema import get_connection
from backend.ingestion.pipeline import run_ingestion_pipeline


class Day1PipelineAndQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp_dir = tempfile.TemporaryDirectory()
        root = Path(cls.tmp_dir.name)
        cls.db_path = root / "test_placemate.db"
        cls.chunks_path = root / "chunks.json"
        cls.eval_path = root / "eval_questions.json"
        cls.adv_path = root / "adversarial_queries.json"
        cls.report_path = root / "ingestion_report.json"

        cls.report = run_ingestion_pipeline(
            db_path=cls.db_path,
            chunks_path=cls.chunks_path,
            eval_path=cls.eval_path,
            adversarial_path=cls.adv_path,
            report_path=cls.report_path,
            simulate_3x_interview_duplication=True,
        )
        cls.repo = PlacementRepository(db_path=cls.db_path)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp_dir.cleanup()

    def test_ingestion_counts_and_deduplication(self) -> None:
        counts = self.report["counts"]
        self.assertEqual(counts["companies"], 20)
        self.assertEqual(counts["interview_rounds_raw"], 57)  # 19 rounds * 3x duplication
        self.assertEqual(counts["interview_rounds_deduped"], 19)
        self.assertEqual(counts["interview_duplicates_removed"], 38)
        self.assertEqual(counts["hiring_rows"], 20)
        self.assertEqual(counts["trend_rows"], 40)
        self.assertEqual(counts["conflict_rows"], 5)
        self.assertEqual(counts["overall_stats_rows"], 20)
        self.assertEqual(counts["total_chunks"], 110)
        self.assertTrue(self.report["within_target_range"])

    def test_eval_and_adversarial_excluded_from_chunks(self) -> None:
        chunks = json.loads(self.chunks_path.read_text(encoding="utf-8"))
        eval_qs = json.loads(self.eval_path.read_text(encoding="utf-8"))
        adv_qs = json.loads(self.adv_path.read_text(encoding="utf-8"))

        self.assertEqual(len(eval_qs), 30)
        self.assertEqual(len(adv_qs), 8)
        chunk_texts = "\n".join(c["content"] for c in chunks)
        self.assertNotIn("What is Infosys's current stock price?", chunk_texts)
        self.assertNotIn("Official Evaluation Query Set", chunk_texts)

    def test_multi_hop_and_official_eval_sql_ground_truth(self) -> None:
        # Eligibility for CGPA 7.6, 1 backlog from Section 1 table:
        # Qualifying companies: Qualcomm (41.3), Amazon (28.6), IBM (27.5), Wipro (26.1), Microsoft (21.4), Samsung R&D (7.6)
        q1 = self.repo.check_eligibility(cgpa=7.6, backlogs=1)
        self.assertEqual(
            [c["company"] for c in q1],
            ["Qualcomm", "Amazon", "IBM", "Wipro", "Microsoft", "Samsung R&D"],
        )
        self.assertEqual(q1[0]["package_lpa"], 41.3)

        # Eval H1: CGPA 7.0, 1 backlog, no bond -> Microsoft (21.4 LPA; IBM requires 7.5, Intel/TCS/Infosys require 7.0-8.0 and 0 backlogs)
        h1 = self.repo.check_eligibility(cgpa=7.0, backlogs=1, bond_free_only=True)
        self.assertEqual([c["company"] for c in h1], ["Microsoft"])

        # Eval X3: CGPA 5.0 -> no eligible companies
        x3 = self.repo.check_eligibility(cgpa=5.0, backlogs=0)
        self.assertEqual(x3, [])

        # Eval H2: Python-focused company hiring most Interns -> Oracle (95 interns)
        h2 = self.repo.get_hiring_leaders(role="intern", tech_focus="Python")
        self.assertEqual(h2[0]["company"], "Oracle")
        self.assertEqual(h2[0]["intern"], 95)

        # Eval M7: Most Interns overall -> Oracle (95 interns)
        m7 = self.repo.get_hiring_leaders(role="intern")
        self.assertEqual(m7[0]["company"], "Oracle")

        # Eval M9: Largest package growth 2021-2024 -> Infosys (+6.9 LPA)
        m9 = self.repo.get_package_growth_ranking(2021, 2024)
        self.assertEqual(m9[0]["company"], "Infosys")
        self.assertEqual(m9[0]["absolute_growth"], 6.9)

        # Eval H6: Best package-to-CGPA ratio -> Cognizant vs Google vs Intel vs Infosys vs Capgemini
        # Intel: 41.4 / 7.0 = 5.9143; Google: 42.0 / 7.4 = 5.6757; Qualcomm: 41.3 / 7.2 = 5.7361
        h6 = self.repo.get_package_to_cgpa_ratios()
        self.assertEqual(h6[0]["company"], "Intel")

    def test_conflict_and_alias_handling(self) -> None:
        amazon_conflict = self.repo.get_conflicts("Amazon")
        self.assertEqual(len(amazon_conflict), 1)
        self.assertEqual(amazon_conflict[0]["cgpa_official"], 6.4)
        self.assertEqual(amazon_conflict[0]["cgpa_portal"], 7.0)

        samsung = self.repo.get_company_profile("Samsung R&D;")
        self.assertIsNotNone(samsung)
        self.assertEqual(samsung["company"], "Samsung R&D")

        with closing(get_connection(self.db_path)) as conn:
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            self.assertEqual(chunk_count, 110)


if __name__ == "__main__":
    unittest.main()
