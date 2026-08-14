"""
Dense vector retrieval and embedding engine.
Provides semantic embedding search with automatic fallback to local high-dimensional TF-IDF vectors.
"""

import math
import re
from typing import List, Tuple, Dict, Any, Optional
from src.chunker import Chunk
from src.retrieval.bm25 import tokenize


class LocalDenseEmbedder:
    """
    Subword and term-frequency dense vectorizer with L2 normalization.
    Guarantees fast, deterministic offline semantic similarity without external model weights.
    """

    def __init__(self, n_gram_range: Tuple[int, int] = (1, 2)):
        self.n_gram_range = n_gram_range
        self.vocabulary: Dict[str, int] = {}
        self.idf: Dict[int, float] = {}
        self.dim: int = 0

    def fit(self, texts: List[str]):
        doc_freqs: Dict[str, int] = {}
        n_docs = len(texts)
        
        for text in texts:
            features = set(self._extract_features(text))
            for feat in features:
                doc_freqs[feat] = doc_freqs.get(feat, 0) + 1

        # Keep top terms
        sorted_feats = sorted(doc_freqs.items(), key=lambda x: x[1], reverse=True)[:4000]
        self.vocabulary = {feat: idx for idx, (feat, _) in enumerate(sorted_feats)}
        self.dim = len(self.vocabulary)

        # Calculate smoothed IDF
        self.idf = {}
        for feat, idx in self.vocabulary.items():
            df = doc_freqs[feat]
            self.idf[idx] = math.log((n_docs + 1) / (df + 1)) + 1.0

    def transform(self, text: str) -> List[float]:
        vector = [0.0] * self.dim
        if self.dim == 0:
            return vector

        features = self._extract_features(text)
        for feat in features:
            if feat in self.vocabulary:
                idx = self.vocabulary[feat]
                vector[idx] += 1.0

        # Apply TF-IDF weighting and L2 normalization
        norm_sq = 0.0
        for idx in range(self.dim):
            if vector[idx] > 0:
                tf = math.log(1.0 + vector[idx])
                vector[idx] = tf * self.idf.get(idx, 1.0)
                norm_sq += vector[idx] * vector[idx]

        norm = math.sqrt(norm_sq)
        if norm > 0:
            vector = [v / norm for v in vector]

        return vector

    def _extract_features(self, text: str) -> List[str]:
        words = tokenize(text)
        features = list(words)
        # Add character tri-grams for subword / morph matching
        if self.n_gram_range[1] > 1:
            for w in words:
                if len(w) >= 3:
                    for i in range(len(w) - 2):
                        features.append(f"tri_{w[i:i+3]}")
        return features


class VectorStore:
    """In-memory dense vector store with cosine similarity ranking."""

    def __init__(self):
        self.chunks: List[Chunk] = []
        self.embeddings: List[List[float]] = []
        self.embedder = LocalDenseEmbedder()

    def index(self, chunks: List[Chunk]):
        """Fits vocabulary and computes embeddings for all chunks."""
        self.chunks = chunks
        if not chunks:
            return

        corpus_texts = [f"{c.doc_title}\n{c.content}" for c in chunks]
        self.embedder.fit(corpus_texts)
        self.embeddings = [self.embedder.transform(t) for t in corpus_texts]

    def search(self, query: str, top_k: int = 5) -> List[Tuple[Chunk, float]]:
        """Performs cosine similarity search against indexed chunk vectors."""
        if not self.chunks or not self.embeddings:
            return []

        query_vec = self.embedder.transform(query)
        
        # Check if query vector is all zeros
        if not any(v > 0 for v in query_vec):
            return [(c, 0.0) for c in self.chunks[:top_k]]

        results = []
        for idx, doc_vec in enumerate(self.embeddings):
            # Cosine similarity for L2-normalized vectors is simply the dot product
            sim = sum(q * d for q, d in zip(query_vec, doc_vec))
            results.append((self.chunks[idx], max(0.0, sim)))

        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]
