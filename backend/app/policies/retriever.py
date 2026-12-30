"""
BM25-based policy retriever.

Usage:
    from app.policies.retriever import PolicyRetriever
    retriever = PolicyRetriever()
    result = retriever.search("enterprise refund window")
"""

import re
import string
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from app.policies.loader import PolicyChunk, get_chunks

# Minimum BM25 score to consider a result relevant.
# Below this threshold the agent should say "I don't know."
_SCORE_THRESHOLD = 4.5


@dataclass
class SearchResult:
    chunk: PolicyChunk
    score: float

    @property
    def citation(self) -> str:
        return self.chunk.citation


def _tokenise(text: str) -> list[str]:
    text = text.lower()
    text = re.sub(r"[" + re.escape(string.punctuation) + r"]", " ", text)
    return [t for t in text.split() if len(t) > 1]


class PolicyRetriever:
    def __init__(self) -> None:
        self._chunks = get_chunks()
        tokenised = [_tokenise(c.text) for c in self._chunks]
        self._bm25 = BM25Okapi(tokenised)

    def search(self, query: str, k: int = 4) -> list[SearchResult]:
        """Return up to k chunks ranked by BM25 score, highest first."""
        tokens = _tokenise(query)
        scores = self._bm25.get_scores(tokens)
        ranked = sorted(
            zip(scores, self._chunks), key=lambda x: x[0], reverse=True
        )
        return [
            SearchResult(chunk=chunk, score=float(score))
            for score, chunk in ranked[:k]
            if float(score) > 0
        ]

    def search_with_threshold(
        self, query: str, k: int = 4
    ) -> tuple[list[SearchResult], bool]:
        """
        Returns (results, should_escalate).
        should_escalate=True means the top score is below threshold —
        the agent should admit it doesn't know and escalate.
        """
        results = self.search(query, k=k)
        if not results or results[0].score < _SCORE_THRESHOLD:
            return results, True
        return results, False

    def format_context(self, results: list[SearchResult]) -> str:
        """Format retrieved chunks into a context block for the LLM prompt."""
        parts = []
        for r in results:
            parts.append(
                f"--- {r.citation} ---\n{r.chunk.text}"
            )
        return "\n\n".join(parts)

    def extract_citations(self, results: list[SearchResult]) -> list[str]:
        return [r.citation for r in results]


# Module-level singleton
_retriever: PolicyRetriever | None = None


def get_retriever() -> PolicyRetriever:
    global _retriever
    if _retriever is None:
        _retriever = PolicyRetriever()
    return _retriever
