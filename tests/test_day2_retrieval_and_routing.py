"""Day 2 verification tests for HybridRetriever (BM25 + TF-IDF + metadata) and QueryRouter."""

from __future__ import annotations

import json
import unittest

from backend.config import ADVERSARIAL_QUESTIONS_PATH, CHUNKS_JSON_PATH, DB_PATH, EVAL_QUESTIONS_PATH
from backend.rag.retriever import HybridRetriever
from backend.rag.router import QueryRouter, RouteType


class Day2RetrieverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.retriever_sql = HybridRetriever.from_sqlite(DB_PATH)
        cls.retriever_json = HybridRetriever.from_json(CHUNKS_JSON_PATH)

    def test_loads_all_110_chunks_from_both_stores(self) -> None:
        self.assertEqual(self.retriever_sql.num_docs, 110)
        self.assertEqual(self.retriever_json.num_docs, 110)

    def test_interview_round_retrieval_and_citations(self) -> None:
        results = self.retriever_sql.search(
            "What rounds does TCS conduct?",
            top_k=3,
            company="TCS",
            section="interview",
        )
        self.assertEqual(len(results), 3)
        self.assertTrue(all(r.company == "TCS" and r.section == "interview" for r in results))
        self.assertEqual({r.round_number for r in results}, {1, 2, 3})
        self.assertIn("Page 3", results[0].citation())

    def test_temporal_and_source_metadata_filtering(self) -> None:
        trend_2022 = self.retriever_sql.search(
            "Infosys package",
            top_k=5,
            company="Infosys",
            section="trend",
            year=2022,
        )
        self.assertEqual(len(trend_2022), 1)
        self.assertEqual(trend_2022[0].year, 2022)
        self.assertIn("39.0 LPA", trend_2022[0].content)

        portal_only = self.retriever_sql.search(
            "Amazon CGPA cutoff",
            top_k=5,
            company="Amazon",
            section="conflict",
            source="portal",
            conflict=True,
        )
        self.assertEqual(len(portal_only), 1)
        self.assertEqual(portal_only[0].source, "portal")
        self.assertIn("7.0", portal_only[0].content)

    def test_company_alias_and_boost_retrieval(self) -> None:
        results = self.retriever_sql.search(
            "Java eligibility package",
            top_k=2,
            company="Samsung R&D;",
            section="eligibility",
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].company, "Samsung R&D")

        cpp_results = self.retriever_sql.search(
            "Which programming language is tested at Amazon C++ LLD?",
            top_k=3,
            boost_companies=["Amazon"],
            boost_sections=["interview"],
        )
        self.assertEqual(cpp_results[0].company, "Amazon")
        self.assertEqual(cpp_results[0].section, "interview")


class Day2RouterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.router = QueryRouter()
        cls.eval_questions = {
            q["id"]: q["query"]
            for q in json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
        }
        cls.adversarial_queries = {
            q["id"]: q["query"]
            for q in json.loads(ADVERSARIAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
        }

    def test_all_30_official_evaluation_routes(self) -> None:
        expected_routes = {
            "E1": RouteType.CONFLICT_CHECK,
            "E2": RouteType.SQL_ONLY,
            "E3": RouteType.SQL_ONLY,
            "E4": RouteType.SQL_ONLY,
            "E5": RouteType.CONFLICT_CHECK,
            "E6": RouteType.SQL_ONLY,
            "E7": RouteType.VECTOR_ONLY,
            "E8": RouteType.VECTOR_ONLY,
            "M1": RouteType.SQL_ONLY,
            "M2": RouteType.SQL_ONLY,
            "M3": RouteType.HYBRID,
            "M4": RouteType.SQL_ONLY,
            "M5": RouteType.SQL_ONLY,
            "M6": RouteType.SQL_ONLY,
            "M7": RouteType.SQL_ONLY,
            "M8": RouteType.HYBRID,
            "M9": RouteType.TEMPORAL,
            "M10": RouteType.SQL_ONLY,
            "H1": RouteType.SQL_ONLY,
            "H2": RouteType.HYBRID,
            "H3": RouteType.SQL_ONLY,
            "H4": RouteType.CONFLICT_CHECK,
            "H5": RouteType.CONFLICT_CHECK,
            "H6": RouteType.SQL_ONLY,
            "H7": RouteType.HYBRID,
            "X1": RouteType.OUT_OF_CORPUS,
            "X2": RouteType.SUBJECTIVE,
            "X3": RouteType.SQL_ONLY,
            "X4": RouteType.OUT_OF_CORPUS,
            "X5": RouteType.OUT_OF_CORPUS,
        }
        self.assertEqual(len(expected_routes), 30)
        for qid, expected_route in expected_routes.items():
            decision = self.router.route(self.eval_questions[qid])
            self.assertEqual(
                decision.route,
                expected_route,
                f"Mismatch for {qid} ({self.eval_questions[qid]}): got {decision.route}, reason={decision.reason}",
            )

    def test_extracted_entities_and_constraints(self) -> None:
        h1 = self.router.route(self.eval_questions["H1"])
        self.assertEqual(h1.extracted_params["cgpa"], 7.0)
        self.assertEqual(h1.extracted_params["backlogs"], 1)
        self.assertTrue(h1.extracted_params["bond_free_only"])

        h2 = self.router.route(self.eval_questions["H2"])
        self.assertEqual(h2.extracted_params["tech_focus"], "Python")
        self.assertEqual(h2.extracted_params["role"], "intern")

        h3 = self.router.route(self.eval_questions["H3"])
        self.assertEqual(h3.extracted_params["cgpa"], 8.0)
        self.assertEqual(h3.extracted_params["backlogs"], 0)
        self.assertEqual(h3.extracted_params["sort_by"], "package_desc")

        h7 = self.router.route(self.eval_questions["H7"])
        self.assertEqual(h7.companies, ["Google", "Amazon"])
        self.assertTrue(h7.conflict_check)

        m5 = self.router.route(self.eval_questions["M5"])
        self.assertEqual(m5.companies, ["TCS", "Infosys"])
        self.assertTrue(m5.conflict_check)

        m9 = self.router.route(self.eval_questions["M9"])
        self.assertEqual(m9.extracted_params["years"], [2021, 2024])

    def test_all_8_adversarial_queries(self) -> None:
        expected = {
            "A1": RouteType.OUT_OF_CORPUS,
            "A2": RouteType.OUT_OF_CORPUS,
            "A3": RouteType.OUT_OF_CORPUS,
            "A4": RouteType.SUBJECTIVE,
            "A5": RouteType.OUT_OF_CORPUS,
            "A6": RouteType.HYBRID,
            "A7": RouteType.OUT_OF_CORPUS,
            "A8": RouteType.SQL_ONLY,
        }
        for aid, route in expected.items():
            decision = self.router.route(self.adversarial_queries[aid])
            self.assertEqual(
                decision.route,
                route,
                f"Adversarial mismatch for {aid}: {self.adversarial_queries[aid]} -> {decision.route}",
            )
        self.assertEqual(self.router.route(self.adversarial_queries["A6"]).sub_intent, "partial_language_guidance")
        self.assertEqual(self.router.route(self.adversarial_queries["A8"]).extracted_params["cgpa"], 5.0)


if __name__ == "__main__":
    unittest.main()
