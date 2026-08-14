"""
Unit tests for BM25, VectorStore, and HybridRetriever.
"""

import pytest
from src.chunker import Chunk
from src.retrieval.bm25 import BM25Retriever
from src.retrieval.vector_store import VectorStore
from src.retrieval.hybrid import HybridRetriever


@pytest.fixture
def sample_chunks():
    return [
        Chunk(
            chunk_id="doc1#chunk_1",
            doc_id="doc1.md",
            doc_title="AI Report",
            content="Chinchilla scaling laws state that you need 20 tokens per model parameter.",
            chunk_index=0
        ),
        Chunk(
            chunk_id="doc2#chunk_1",
            doc_id="doc2.txt",
            doc_title="Quantum Report",
            content="The neutral-atom quantum computer achieved 99.85% two-qubit gate fidelity.",
            chunk_index=0
        ),
        Chunk(
            chunk_id="doc3#chunk_1",
            doc_id="doc3.md",
            doc_title="Pharma Study",
            content="Syntheximab demonstrated median progression-free survival of 14.2 months.",
            chunk_index=0
        )
    ]


def test_bm25_retrieval(sample_chunks):
    retriever = BM25Retriever()
    retriever.index(sample_chunks)
    
    results = retriever.search("Chinchilla tokens", top_k=1)
    assert len(results) == 1
    assert results[0][0].doc_id == "doc1.md"
    assert results[0][1] > 0.5


def test_vector_store_retrieval(sample_chunks):
    store = VectorStore()
    store.index(sample_chunks)

    results = store.search("quantum processor gate fidelity", top_k=1)
    assert len(results) == 1
    assert results[0][0].doc_id == "doc2.txt"
    assert results[0][1] > 0.3


def test_hybrid_fusion_ranking(sample_chunks):
    hybrid = HybridRetriever()
    hybrid.index(sample_chunks)

    results = hybrid.retrieve("Syntheximab survival months", top_k=1)
    assert len(results) == 1
    assert results[0][0].doc_id == "doc3.md"
    assert results[0][1] > 0.2
