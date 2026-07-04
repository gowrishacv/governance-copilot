"""Hybrid retrieval: Qdrant dense-vector search reranked by keyword overlap.

ponytail: keyword score is a plain token-overlap count, not BM25/sparse
vectors. Swap in Qdrant's sparse-vector support if recall on rare legal
terms (e.g. article cross-references) turns out to need it.
"""
import re
from dataclasses import dataclass

from rag.embed import COLLECTION, embed_text, get_client

TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass
class RetrievedChunk:
    article: str
    title: str
    text: str
    vector_score: float
    keyword_score: int
    combined_score: float


def _tokenize(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower()))


def hybrid_search(query: str, top_k: int = 5, candidate_pool: int = 20) -> list[RetrievedChunk]:
    client = get_client()
    query_vector = embed_text(query)
    query_tokens = _tokenize(query)

    hits = client.query_points(
        collection_name=COLLECTION,
        query=query_vector,
        limit=candidate_pool,
    ).points

    results = []
    for hit in hits:
        payload = hit.payload or {}
        text = payload.get("text", "")
        keyword_score = len(query_tokens & _tokenize(text))
        results.append(
            RetrievedChunk(
                article=payload.get("article", ""),
                title=payload.get("title", ""),
                text=text,
                vector_score=hit.score,
                keyword_score=keyword_score,
                combined_score=hit.score + 0.05 * keyword_score,
            )
        )

    results.sort(key=lambda r: r.combined_score, reverse=True)
    return results[:top_k]
