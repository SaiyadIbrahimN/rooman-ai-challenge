"""
Hybrid Retrieval Engine.
Fuses BM25 Lexical search with Dense Vector Similarity using Reciprocal Rank Fusion (RRF)
and weighted score normalization.
"""

from typing import List, Tuple, Dict, Any, Optional
from src.chunker import Chunk
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.vector_store import VectorStore


class HybridRetriever:
    """Combines BM25 and Vector Search with Reciprocal Rank Fusion."""

    def __init__(
        self,
        bm25_weight: float = 0.45,
        dense_weight: float = 0.55,
        rrf_k: int = 60,
        relevance_threshold: float = 0.12
    ):
        self.bm25_weight = bm25_weight
        self.dense_weight = dense_weight
        self.rrf_k = rrf_k
        self.relevance_threshold = relevance_threshold

        self.bm25 = BM25Retriever()
        self.vector_store = VectorStore()
        self.chunks: List[Chunk] = []

    def index(self, chunks: List[Chunk]):
        """Indexes chunks in both BM25 and Dense Vector indexes."""
        self.chunks = chunks
        self.bm25.index(chunks)
        self.vector_store.index(chunks)

    def retrieve(self, query: str, top_k: int = 5) -> List[Tuple[Chunk, float, Dict[str, float]]]:
        """
        Retrieves top_k relevant chunks using hybrid fusion.
        Returns List of tuples: (Chunk, final_fused_score, score_breakdown).
        """
        if not self.chunks:
            return []

        # 1. Run BM25 search (fetch 2x candidates)
        bm25_results = self.bm25.search(query, top_k=min(top_k * 3, len(self.chunks)))
        bm25_map = {chunk.chunk_id: (chunk, score, rank + 1) for rank, (chunk, score) in enumerate(bm25_results)}

        # 2. Run Dense Vector search (fetch 2x candidates)
        dense_results = self.vector_store.search(query, top_k=min(top_k * 3, len(self.chunks)))
        dense_map = {chunk.chunk_id: (chunk, score, rank + 1) for rank, (chunk, score) in enumerate(dense_results)}

        # 3. Reciprocal Rank Fusion + Weighted Score combination
        all_chunk_ids = set(bm25_map.keys()) | set(dense_map.keys())
        scored_candidates = []

        for cid in all_chunk_ids:
            chunk_obj = bm25_map[cid][0] if cid in bm25_map else dense_map[cid][0]
            
            # BM25 component
            if cid in bm25_map:
                _, bm25_score, bm25_rank = bm25_map[cid]
                bm25_rrf = 1.0 / (self.rrf_k + bm25_rank)
            else:
                bm25_score = 0.0
                bm25_rrf = 0.0

            # Dense component
            if cid in dense_map:
                _, dense_score, dense_rank = dense_map[cid]
                dense_rrf = 1.0 / (self.rrf_k + dense_rank)
            else:
                dense_score = 0.0
                dense_rrf = 0.0

            # Hybrid composite score: weighted linear + scaled RRF
            composite_score = (
                (self.bm25_weight * bm25_score + self.dense_weight * dense_score) * 0.7 +
                ((self.bm25_weight * bm25_rrf + self.dense_weight * dense_rrf) * self.rrf_k) * 0.3
            )

            score_breakdown = {
                "bm25_score": round(bm25_score, 4),
                "dense_score": round(dense_score, 4),
                "composite_score": round(composite_score, 4)
            }

            scored_candidates.append((chunk_obj, composite_score, score_breakdown))

        # Sort descending by composite score
        scored_candidates.sort(key=lambda x: x[1], reverse=True)

        # Apply relevance threshold filter: require genuine signal
        filtered = [
            cand for cand in scored_candidates 
            if cand[1] >= self.relevance_threshold and (cand[2]["bm25_score"] > 0.05 or cand[2]["dense_score"] > 0.08)
        ]

        # If no candidates meet the threshold, return empty list (unambiguous out-of-scope)
        return filtered[:top_k]
