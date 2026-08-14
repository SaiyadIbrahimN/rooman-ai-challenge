"""
Main Research Agent Orchestrator (OmniCite AI).
Coordinates document ingestion, chunking, hybrid retrieval, synthesis,
citation verification, and anti-hallucination reporting.
"""

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from src.config import config, SOURCES_DIR
from src.document_loader import DocumentLoader, Document
from src.chunker import SemanticChunker, Chunk
from src.retrieval.hybrid import HybridRetriever
from src.llm.llm_client import LLMClient
from src.citation_validator import CitationValidator, ValidationReport


@dataclass
class ResearchResponse:
    query: str
    answer: str
    retrieved_chunks: List[Dict[str, Any]]
    validation: ValidationReport
    provider_used: str
    execution_time_sec: float
    is_refusal: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "answer": self.answer,
            "provider_used": self.provider_used,
            "execution_time_sec": round(self.execution_time_sec, 3),
            "is_refusal": self.is_refusal,
            "citation_coverage": self.validation.citation_coverage,
            "faithfulness_score": self.validation.faithfulness_score,
            "total_citations": len(self.validation.citations),
            "hallucination_warnings": self.validation.hallucination_warnings,
            "retrieved_sources": [
                {
                    "chunk_id": c["chunk_id"],
                    "doc_id": c["doc_id"],
                    "title": c["title"],
                    "citation_tag": c["citation_tag"],
                    "score": c["score"],
                    "breakdown": c["breakdown"],
                    "snippet": c["content"][:200] + "..."
                }
                for c in self.retrieved_chunks
            ]
        }


class ResearchAgent:
    """The central agent interface for grounded research and question-answering."""

    def __init__(
        self,
        sources_dir: Optional[str | Path] = None,
        provider: Optional[str] = None,
        top_k: int = config.top_k,
        chunk_size: int = config.chunk_size,
        chunk_overlap: int = config.chunk_overlap
    ):
        self.sources_dir = Path(sources_dir or SOURCES_DIR)
        self.top_k = top_k
        self.chunker = SemanticChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        self.retriever = HybridRetriever(
            bm25_weight=config.bm25_weight,
            dense_weight=config.dense_weight,
            relevance_threshold=config.relevance_threshold
        )
        self.llm = LLMClient(provider=provider)
        self.documents: List[Document] = []
        self.chunks: List[Chunk] = []
        self._is_indexed = False

    def load_and_index(self, directory: Optional[str | Path] = None):
        """Loads all documents from sources directory and builds hybrid index."""
        target_dir = Path(directory) if directory else self.sources_dir
        if not target_dir.exists():
            target_dir.mkdir(parents=True, exist_ok=True)
            print(f"[Agent] Created sources directory: {target_dir}")
            return

        self.documents = DocumentLoader.load_directory(target_dir)
        self.chunks = self.chunker.chunk_documents(self.documents)
        self.retriever.index(self.chunks)
        self._is_indexed = True
        print(f"[Agent] Indexed {len(self.documents)} documents into {len(self.chunks)} semantic chunks.")

    def index_document(self, file_path: str | Path):
        """Indexes a single document dynamically."""
        doc = DocumentLoader.load_file(file_path)
        self.documents.append(doc)
        new_chunks = self.chunker.chunk_document(doc)
        self.chunks.extend(new_chunks)
        self.retriever.index(self.chunks)
        self._is_indexed = True
        return doc, new_chunks

    def answer(self, query: str, top_k: Optional[int] = None) -> ResearchResponse:
        """
        End-to-end research loop:
        1. Retrieve hybrid relevant chunks
        2. Synthesize answer with claim-level citations
        3. Verify grounding and anti-hallucination metrics
        """
        start_time = time.time()
        
        if not self._is_indexed:
            self.load_and_index()

        k = top_k or self.top_k
        retrieved_results = self.retriever.retrieve(query, top_k=k)

        # Generate synthesis via LLM (or deterministic offline synthesizer)
        synthesized_text = self.llm.generate_research_synthesis(query, retrieved_results)

        # Validate citations and grounding
        validation = CitationValidator.validate(synthesized_text, retrieved_results)
        
        elapsed = time.time() - start_time

        # Serialize retrieved chunks for response
        serialized_chunks = [
            {
                "chunk_id": chunk.chunk_id,
                "doc_id": chunk.doc_id,
                "title": chunk.doc_title,
                "citation_tag": chunk.citation_tag,
                "content": chunk.content,
                "score": round(score, 4),
                "breakdown": breakdown
            }
            for chunk, score, breakdown in retrieved_results
        ]

        return ResearchResponse(
            query=query,
            answer=synthesized_text,
            retrieved_chunks=serialized_chunks,
            validation=validation,
            provider_used=self.llm.provider,
            execution_time_sec=elapsed,
            is_refusal=validation.out_of_scope_detected,
            metadata={
                "total_indexed_docs": len(self.documents),
                "total_indexed_chunks": len(self.chunks),
                "top_k": k
            }
        )
