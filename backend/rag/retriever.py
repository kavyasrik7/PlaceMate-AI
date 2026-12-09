"""Hybrid lexical (BM25) + dense TF-IDF vector retriever with metadata filtering."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from backend.config import CHUNKS_JSON_PATH, DB_PATH
from backend.db.schema import get_connection

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for",
    "from", "has", "have", "how", "i", "in", "is", "it", "many", "me", "my",
    "of", "on", "or", "should", "that", "the", "this", "to", "what", "which",
    "who", "with", "would", "can", "all",
}


def tokenize(text: str) -> list[str]:
    """Domain-aware tokenizer preserving tokens like c++, r&d, 7.5, 2024."""
    lowered = text.lower().replace("samsung r&d;", "samsung r&d")
    raw_tokens = re.findall(r"[a-z0-9]+(?:[.+&#-][a-z0-9]+)*\+{0,2}", lowered)
    tokens: list[str] = []
    for tok in raw_tokens:
        cleaned = tok.strip(".-")
        if not cleaned or cleaned in STOPWORDS:
            continue
        tokens.append(cleaned)
    return tokens


@dataclass(frozen=True)
class RetrievalResult:
    chunk_id: str
    content: str
    section: str
    company: str | None
    year: int | None
    round_number: int | None
    chart_type: str | None
    source: str
    conflict: bool
    page: int
    score: float
    bm25_score: float
    vector_score: float
    metadata_boost: float

    def citation(self) -> str:
        section_labels = {
            "eligibility": "Section 1: Company Eligibility Profiles",
            "interview": "Section 2: Interview Experience Summaries",
            "hiring": "Section 3: Hiring Distribution by Role",
            "trend": "Section 5: Placement Trend Data (2021-2024)",
            "conflict": "Section 6: Conflicting Data",
            "statistics": "Section 7: Overall Placement Statistics",
        }
        label = section_labels.get(self.section, self.section)
        return f"{label}, Page {self.page}"


class HybridRetriever:
    """In-memory BM25 + TF-IDF cosine retriever with strict metadata filtering."""

    def __init__(self, chunks: list[dict[str, Any]], k1: float = 1.5, b: float = 0.75) -> None:
        if not chunks:
            raise ValueError("Cannot initialize HybridRetriever with an empty chunk list.")
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.num_docs = len(chunks)

        # Build BM25 + TF-IDF structures
        self.doc_tokens: list[list[str]] = [tokenize(c["content"]) for c in chunks]
        self.doc_tf: list[Counter[str]] = [Counter(toks) for toks in self.doc_tokens]
        self.doc_lengths = np.array([max(1, len(toks)) for toks in self.doc_tokens], dtype=np.float64)
        self.avgdl = float(self.doc_lengths.mean())

        self.df: Counter[str] = Counter()
        for tf in self.doc_tf:
            for term in tf.keys():
                self.df[term] += 1

        self.vocab: dict[str, int] = {term: idx for idx, term in enumerate(sorted(self.df.keys()))}
        self.idf_vec = np.zeros(len(self.vocab), dtype=np.float64)
        self.bm25_idf: dict[str, float] = {}

        for term, idx in self.vocab.items():
            df_t = self.df[term]
            self.idf_vec[idx] = math.log((1.0 + self.num_docs) / (1.0 + df_t)) + 1.0
            self.bm25_idf[term] = math.log(1.0 + (self.num_docs - df_t + 0.5) / (df_t + 0.5))

        # Precompute L2-normalized TF-IDF matrix (num_docs x vocab_size)
        matrix = np.zeros((self.num_docs, len(self.vocab)), dtype=np.float64)
        for doc_idx, tf in enumerate(self.doc_tf):
            for term, count in tf.items():
                col = self.vocab[term]
                matrix[doc_idx, col] = (1.0 + math.log(count)) * self.idf_vec[col]
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0.0] = 1.0
        self.tfidf_matrix = matrix / norms

    @classmethod
    def from_json(cls, chunks_path: Path | str = CHUNKS_JSON_PATH) -> "HybridRetriever":
        data = json.loads(Path(chunks_path).read_text(encoding="utf-8"))
        return cls(data)

    @classmethod
    def from_sqlite(cls, db_path: Path | str = DB_PATH) -> "HybridRetriever":
        with closing(get_connection(db_path)) as conn:
            rows = conn.execute(
                """
                SELECT chunk_id, content, content_hash, section, company, year,
                       round_number, chart_type, source, conflict, page, token_estimate
                FROM chunks
                ORDER BY rowid ASC
                """
            ).fetchall()
            chunks = []
            for r in rows:
                d = dict(r)
                d["conflict"] = bool(d["conflict"])
                chunks.append(d)
        return cls(chunks)

    def _matches_filters(
        self,
        chunk: dict[str, Any],
        *,
        company: str | None = None,
        companies: list[str] | None = None,
        section: str | None = None,
        sections: list[str] | None = None,
        year: int | None = None,
        round_number: int | None = None,
        chart_type: str | None = None,
        source: str | None = None,
        conflict: bool | None = None,
    ) -> bool:
        chunk_company = (chunk.get("company") or "").lower()
        if company and chunk_company != company.strip().rstrip(";").lower():
            return False
        if companies:
            allowed = {c.strip().rstrip(";").lower() for c in companies}
            if chunk_company not in allowed:
                return False
        if section and chunk.get("section") != section:
            return False
        if sections and chunk.get("section") not in set(sections):
            return False
        if year is not None and chunk.get("year") != year:
            return False
        if round_number is not None and chunk.get("round_number") != round_number:
            return False
        if chart_type and chunk.get("chart_type") != chart_type:
            return False
        if source and chunk.get("source") != source:
            return False
        if conflict is not None and bool(chunk.get("conflict")) != conflict:
            return False
        return True

    def _query_vector(self, query_tokens: list[str]) -> np.ndarray:
        vec = np.zeros(len(self.vocab), dtype=np.float64)
        q_tf = Counter(query_tokens)
        for term, count in q_tf.items():
            col = self.vocab.get(term)
            if col is not None:
                vec[col] = (1.0 + math.log(count)) * self.idf_vec[col]
        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        company: str | None = None,
        companies: list[str] | None = None,
        section: str | None = None,
        sections: list[str] | None = None,
        year: int | None = None,
        round_number: int | None = None,
        chart_type: str | None = None,
        source: str | None = None,
        conflict: bool | None = None,
        boost_companies: list[str] | None = None,
        boost_sections: list[str] | None = None,
    ) -> list[RetrievalResult]:
        """Search chunks with BM25 + TF-IDF cosine fusion and optional metadata filters."""
        candidate_indices = [
            idx
            for idx, chunk in enumerate(self.chunks)
            if self._matches_filters(
                chunk,
                company=company,
                companies=companies,
                section=section,
                sections=sections,
                year=year,
                round_number=round_number,
                chart_type=chart_type,
                source=source,
                conflict=conflict,
            )
        ]
        if not candidate_indices:
            return []

        q_tokens = tokenize(query)
        q_vec = self._query_vector(q_tokens)

        # Compute BM25 & cosine scores over candidate indices
        bm25_raw = np.zeros(len(candidate_indices), dtype=np.float64)
        vec_scores = self.tfidf_matrix[candidate_indices] @ q_vec

        for pos, doc_idx in enumerate(candidate_indices):
            tf = self.doc_tf[doc_idx]
            dl = self.doc_lengths[doc_idx]
            score = 0.0
            for term in q_tokens:
                if term not in tf:
                    continue
                freq = tf[term]
                idf = self.bm25_idf.get(term, 0.0)
                denom = freq + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                score += idf * ((freq * (self.k1 + 1.0)) / denom)
            bm25_raw[pos] = score

        max_bm25 = float(bm25_raw.max()) if len(bm25_raw) > 0 else 0.0
        bm25_norm = bm25_raw / max_bm25 if max_bm25 > 0.0 else bm25_raw

        boost_co_set = {c.strip().rstrip(";").lower() for c in (boost_companies or [])}
        boost_sec_set = set(boost_sections or [])

        results: list[RetrievalResult] = []
        for pos, doc_idx in enumerate(candidate_indices):
            chunk = self.chunks[doc_idx]
            meta_boost = 0.0
            if boost_co_set and (chunk.get("company") or "").lower() in boost_co_set:
                meta_boost += 0.25
            if boost_sec_set and chunk.get("section") in boost_sec_set:
                meta_boost += 0.15

            combined = (0.55 * float(bm25_norm[pos])) + (0.45 * float(vec_scores[pos])) + meta_boost
            results.append(
                RetrievalResult(
                    chunk_id=chunk["chunk_id"],
                    content=chunk["content"],
                    section=chunk["section"],
                    company=chunk.get("company"),
                    year=chunk.get("year"),
                    round_number=chunk.get("round_number"),
                    chart_type=chunk.get("chart_type"),
                    source=chunk.get("source", "official"),
                    conflict=bool(chunk.get("conflict", False)),
                    page=int(chunk["page"]),
                    score=round(combined, 4),
                    bm25_score=round(float(bm25_raw[pos]), 4),
                    vector_score=round(float(vec_scores[pos]), 4),
                    metadata_boost=round(meta_boost, 4),
                )
            )

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]
