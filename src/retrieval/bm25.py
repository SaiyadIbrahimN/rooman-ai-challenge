"""
BM25 Lexical Retrieval Engine.
Handles exact term matching, acronyms, dates, and domain-specific terminology.
"""

import math
import re
from collections import Counter
from typing import List, Dict, Tuple, Any
from src.chunker import Chunk


# Standard lightweight English stopwords
STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", 
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", 
    "by", "could", "did", "do", "does", "doing", "down", "during", "each", "few", "for", "from", 
    "further", "had", "has", "have", "having", "he", "her", "here", "hers", "herself", "him", 
    "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just", 
    "me", "more", "most", "my", "myself", "no", "nor", "not", "of", "off", "on", "once", 
    "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same", 
    "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs", "them", 
    "themselves", "then", "there", "these", "they", "this", "those", "through", "to", "too", 
    "under", "until", "up", "very", "was", "we", "were", "what", "when", "where", "which", 
    "while", "who", "whom", "why", "with", "would", "you", "your", "yours", "yourself", "yourselves"
}


def tokenize(text: str) -> List[str]:
    """Tokenizes text into lowercase alphanumeric tokens, filtering stopwords."""
    tokens = re.findall(r'\b[a-zA-Z0-9_$-]+\b', text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


class BM25Retriever:
    """Pure-Python BM25Okapi implementation with zero external runtime dependencies."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.chunks: List[Chunk] = []
        self.corpus_size: int = 0
        self.avgdl: float = 0.0
        self.doc_freqs: Dict[str, int] = {}
        self.idf: Dict[str, float] = {}
        self.doc_lens: List[int] = []
        self.tokenized_corpus: List[List[str]] = []

    def index(self, chunks: List[Chunk]):
        """Indexes a list of chunks."""
        self.chunks = chunks
        self.corpus_size = len(chunks)
        if self.corpus_size == 0:
            return

        self.tokenized_corpus = [tokenize(chunk.content + " " + chunk.doc_title) for chunk in chunks]
        self.doc_lens = [len(doc) for doc in self.tokenized_corpus]
        self.avgdl = sum(self.doc_lens) / (self.corpus_size if self.corpus_size > 0 else 1)

        # Compute document frequencies
        self.doc_freqs = {}
        for doc in self.tokenized_corpus:
            seen = set(doc)
            for word in seen:
                self.doc_freqs[word] = self.doc_freqs.get(word, 0) + 1

        # Compute IDF with Robertson-Spärck Jones formula
        self.idf = {}
        for word, freq in self.doc_freqs.items():
            # Standard smoothed BM25 IDF
            idf_val = math.log((self.corpus_size - freq + 0.5) / (freq + 0.5) + 1.0)
            self.idf[word] = max(idf_val, 0.01)

    def search(self, query: str, top_k: int = 5) -> List[Tuple[Chunk, float]]:
        """Scores all indexed chunks against query and returns top_k (chunk, score) pairs."""
        if not self.chunks or self.corpus_size == 0:
            return []

        query_tokens = tokenize(query)
        if not query_tokens:
            return [(chunk, 0.0) for chunk in self.chunks[:top_k]]

        scores: List[float] = [0.0] * self.corpus_size

        for token in query_tokens:
            if token not in self.idf:
                continue
            idf_val = self.idf[token]

            for idx, doc in enumerate(self.tokenized_corpus):
                doc_len = self.doc_lens[idx]
                if doc_len == 0:
                    continue
                
                # Count frequency of token in this chunk
                freq = doc.count(token)
                if freq == 0:
                    continue

                numerator = freq * (self.k1 + 1.0)
                denominator = freq + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avgdl))
                scores[idx] += idf_val * (numerator / denominator)

        # Normalize BM25 scores to [0, 1] range
        max_score = max(scores) if scores and max(scores) > 0 else 1.0
        normalized_results = []
        for idx, score in enumerate(scores):
            norm_score = score / max_score if max_score > 0 else 0.0
            normalized_results.append((self.chunks[idx], norm_score))

        # Sort descending by score
        normalized_results.sort(key=lambda x: x[1], reverse=True)
        return normalized_results[:top_k]
