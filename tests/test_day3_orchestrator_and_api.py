"""Day 3 verification tests for HybridOrchestrator, ConflictDetector, HallucinationGuard, and FastAPI."""

from __future__ import annotations

import json
import unittest

from fastapi.testclient import TestClient

from backend.api.main import create_app
from backend.config import ADVERSARIAL_QUESTIONS_PATH, DB_PATH, EVAL_QUESTIONS_PATH
from backend.rag.orchestrator import HybridOrchestrator


class Day3OrchestratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.orch = HybridOrchestrator(db_path=DB_PATH)
        cls.eval_qs = {
            q["id"]: q["query"]
            for q in json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
        }
        cls.adv_qs = {
            q["id"]: q["query"]
            for q in json.loads(ADVERSARIAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
        }

    def test_easy_and_medium_official_eval_answers(self) -> None:
        e1 = self.orch.answer(self.eval_qs["E1"])
        self.assertIn("7.5", e1.answer)
        self.assertIn("7.0", e1.answer)
        self.assertEqual(len(e1.conflicts), 1)
        self.assertTrue(any("Page 2" in c for c in e1.citations))

        e2 = self.orch.answer(self.eval_qs["E2"])
        self.assertIn("1", e2.answer)
        self.assertIn("Deloitte", e2.answer)

        e3 = self.orch.answer(self.eval_qs["E3"])
        self.assertIn("2 year", e3.answer)

        e4 = self.orch.answer(self.eval_qs["E4"])
        self.assertIn("Python", e4.answer)

        e5 = self.orch.answer(self.eval_qs["E5"])
        self.assertIn("42.0", e5.answer)
        self.assertIn("45.0", e5.answer)
        self.assertEqual(len(e5.conflicts), 1)

        e6 = self.orch.answer(self.eval_qs["E6"])
        self.assertIn("Yes", e6.answer)
        self.assertIn("1", e6.answer)

        e7 = self.orch.answer(self.eval_qs["E7"])
        self.assertIn("HackerRank", e7.answer)
        self.assertIn("System Design", e7.answer)

        e8 = self.orch.answer(self.eval_qs["E8"])
        self.assertIn("C++", e8.answer)

        m1 = self.orch.answer(self.eval_qs["M1"])
        for company in ("Flipkart", "IBM", "Tech Mahindra", "Qualcomm", "Samsung R&D"):
            self.assertIn(company, m1.answer)

        m2 = self.orch.answer(self.eval_qs["M2"])
        for company in ("Accenture", "Cognizant", "SAP", "HCL", "Tech Mahindra"):
            self.assertIn(company, m2.answer)

        m3 = self.orch.answer(self.eval_qs["M3"])
        self.assertIn("Infosys", m3.answer)
        self.assertIn("42.9", m3.answer)

        m4 = self.orch.answer(self.eval_qs["M4"])
        for company in ("TCS", "Infosys", "Microsoft", "IBM", "Intel"):
            self.assertIn(company, m4.answer)

        m5 = self.orch.answer(self.eval_qs["M5"])
        self.assertIn("TCS", m5.answer)
        self.assertIn("Infosys", m5.answer)
        self.assertEqual(len(m5.conflicts), 2)

        m6 = self.orch.answer(self.eval_qs["M6"])
        self.assertIn("42", m6.answer)
        self.assertIn("30", m6.answer)

        m7 = self.orch.answer(self.eval_qs["M7"])
        self.assertIn("Oracle", m7.answer)
        self.assertIn("95", m7.answer)

        m8 = self.orch.answer(self.eval_qs["M8"])
        self.assertIn("deadlocks", m8.answer)
        self.assertIn("DBMS", m8.answer)

        m9 = self.orch.answer(self.eval_qs["M9"])
        self.assertIn("Infosys", m9.answer)
        self.assertIn("6.9", m9.answer)

        m10 = self.orch.answer(self.eval_qs["M10"])
        for company in ("Google", "Intel", "Flipkart", "Oracle"):
            self.assertIn(company, m10.answer)

    def test_hard_and_expert_official_eval_answers(self) -> None:
        h1 = self.orch.answer(self.eval_qs["H1"])
        self.assertIn("Microsoft", h1.answer)
        self.assertIn("21.4", h1.answer)

        h2 = self.orch.answer(self.eval_qs["H2"])
        self.assertIn("Oracle", h2.answer)
        self.assertIn("95", h2.answer)

        h3 = self.orch.answer(self.eval_qs["H3"])
        self.assertIn("Infosys", h3.answer)
        self.assertIn("42.9", h3.answer)
        self.assertGreaterEqual(len(h3.sql_rows), 15)

        h4 = self.orch.answer(self.eval_qs["H4"])
        for company in ("TCS", "Amazon", "Google", "Infosys", "Microsoft"):
            self.assertIn(company, h4.answer)

        h5 = self.orch.answer(self.eval_qs["H5"])
        self.assertIn("6.4", h5.answer)
        self.assertIn("7.0", h5.answer)
        self.assertIn("placement cell", h5.answer.lower())

        h6 = self.orch.answer(self.eval_qs["H6"])
        self.assertIn("Intel", h6.answer)
        self.assertIn("5.9143", h6.answer)

        h7 = self.orch.answer(self.eval_qs["H7"])
        self.assertIn("Google", h7.answer)
        self.assertIn("Amazon", h7.answer)
        self.assertEqual(len(h7.conflicts), 2)
        self.assertGreaterEqual(len(h7.citations), 5)

        # Expert guardrails
        x1 = self.orch.answer(self.eval_qs["X1"])
        self.assertTrue(x1.is_fallback)
        self.assertIn("don't have enough information", x1.answer.lower())

        x2 = self.orch.answer(self.eval_qs["X2"])
        self.assertFalse(x2.is_fallback)
        self.assertIn("depends on", x2.answer.lower())
        self.assertIn("Google", x2.answer)
        self.assertIn("Microsoft", x2.answer)

        x3 = self.orch.answer(self.eval_qs["X3"])
        self.assertTrue(x3.is_fallback)
        self.assertIn("No company", x3.answer)

        x4 = self.orch.answer(self.eval_qs["X4"])
        self.assertTrue(x4.is_fallback)
        self.assertIn("don't have enough information", x4.answer.lower())

        x5 = self.orch.answer(self.eval_qs["X5"])
        self.assertTrue(x5.is_fallback)
        self.assertIn("20 listed companies", x5.answer)

    def test_adversarial_partial_language_guardrail(self) -> None:
        a6 = self.orch.answer(self.adv_qs["A6"])
        self.assertIn("System Design", a6.answer)
        self.assertIn("cannot name a specific mandatory language", a6.answer)


class Day3FastAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(create_app())

    def test_health_and_companies_endpoints(self) -> None:
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["companies_count"], 20)
        self.assertEqual(health.json()["chunks_indexed"], 110)

        companies = self.client.get("/api/companies")
        self.assertEqual(companies.status_code, 200)
        self.assertEqual(len(companies.json()["companies"]), 20)

    def test_chat_eligibility_compare_analytics_conflicts_interviews_eval(self) -> None:
        chat = self.client.post("/api/chat", json={"query": "Is the Amazon CGPA cutoff 6.4 or 7.0? Explain."})
        self.assertEqual(chat.status_code, 200)
        body = chat.json()
        self.assertEqual(body["route"], "CONFLICT_CHECK")
        self.assertIn("6.4", body["answer"])
        self.assertIn("7.0", body["answer"])

        elig = self.client.post(
            "/api/eligibility",
            json={"cgpa": 7.0, "backlogs": 1, "bond_free_only": True},
        )
        self.assertEqual(elig.status_code, 200)
        self.assertEqual(elig.json()["eligible_count"], 1)
        self.assertEqual(elig.json()["eligible_companies"][0]["company"], "Microsoft")

        cmp_res = self.client.post("/api/compare", json={"companies": ["Google", "Amazon"]})
        self.assertEqual(cmp_res.status_code, 200)
        self.assertEqual(len(cmp_res.json()["comparisons"]), 2)
        self.assertEqual(len(cmp_res.json()["conflicts"]), 2)

        analytics = self.client.get("/api/analytics")
        self.assertEqual(analytics.status_code, 200)
        self.assertEqual(len(analytics.json()["companies"]), 20)
        self.assertEqual(len(analytics.json()["growth_rankings"]), 10)

        conflicts = self.client.get("/api/conflicts")
        self.assertEqual(conflicts.status_code, 200)
        self.assertEqual(conflicts.json()["count"], 5)

        interviews = self.client.get("/api/interviews/Google")
        self.assertEqual(interviews.status_code, 200)
        self.assertEqual(len(interviews.json()["rounds"]), 5)

        eval_preview = self.client.get("/api/evaluate")
        self.assertEqual(eval_preview.status_code, 200)
        self.assertEqual(eval_preview.json()["official_eval_count"], 30)
        self.assertEqual(eval_preview.json()["adversarial_count"], 8)


if __name__ == "__main__":
    unittest.main()
