"""
Semantic and sliding window chunking engine.
Breaks down documents into grounded, referenceable chunks with unique IDs.
"""

import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from src.document_loader import Document


@dataclass
class Chunk:
    chunk_id: str          # e.g. "ai_scaling_laws.md#chunk_1"
    doc_id: str            # e.g. "ai_scaling_laws.md"
    doc_title: str         # e.g. "Ai Scaling Laws"
    content: str           # The textual chunk
    chunk_index: int       # 0-indexed
    section_title: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def citation_tag(self) -> str:
        """Returns the standard bracketed citation format [Doc: <name>, §<chunk_index+1>]."""
        return f"[Doc: {self.doc_id}, §{self.chunk_index + 1}]"


class SemanticChunker:
    """Chunks documents using hierarchical boundaries (headers, paragraphs, sentences)."""

    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_document(self, doc: Document) -> List[Chunk]:
        """Splits a single document into a list of Chunk objects."""
        text = doc.content.strip()
        if not text:
            return []

        # Split into logical sections by headers or double newlines
        paragraphs = self._split_paragraphs(text)
        
        raw_chunks: List[str] = []
        current_chunk = []
        current_length = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            para_len = len(para)

            # If single paragraph is larger than chunk_size, split by sentences
            if para_len > self.chunk_size:
                sentences = self._split_sentences(para)
                for sentence in sentences:
                    sentence_len = len(sentence)
                    if current_length + sentence_len > self.chunk_size and current_chunk:
                        chunk_text = " ".join(current_chunk).strip()
                        raw_chunks.append(chunk_text)
                        
                        # Retain overlap from end of previous chunk
                        overlap_tokens = self._get_overlap_sentences(current_chunk, self.chunk_overlap)
                        current_chunk = overlap_tokens
                        current_length = sum(len(s) for s in current_chunk)
                    
                    current_chunk.append(sentence)
                    current_length += sentence_len
            else:
                if current_length + para_len > self.chunk_size and current_chunk:
                    chunk_text = " ".join(current_chunk).strip()
                    raw_chunks.append(chunk_text)
                    
                    overlap_tokens = self._get_overlap_sentences(current_chunk, self.chunk_overlap)
                    current_chunk = overlap_tokens
                    current_length = sum(len(s) for s in current_chunk)

                current_chunk.append(para)
                current_length += para_len

        if current_chunk:
            final_text = " ".join(current_chunk).strip()
            if final_text and (not raw_chunks or final_text != raw_chunks[-1]):
                raw_chunks.append(final_text)

        # Build formal Chunk objects
        chunks: List[Chunk] = []
        for idx, chunk_text in enumerate(raw_chunks):
            section_title = self._detect_section_title(chunk_text)
            chunk_obj = Chunk(
                chunk_id=f"{doc.doc_id}#chunk_{idx + 1}",
                doc_id=doc.doc_id,
                doc_title=doc.title,
                content=chunk_text,
                chunk_index=idx,
                section_title=section_title,
                metadata={
                    **doc.metadata,
                    "char_count": len(chunk_text),
                    "word_count": len(chunk_text.split()),
                }
            )
            chunks.append(chunk_obj)

        return chunks

    def chunk_documents(self, docs: List[Document]) -> List[Chunk]:
        """Chunks multiple documents in batch."""
        all_chunks = []
        for doc in docs:
            all_chunks.extend(self.chunk_document(doc))
        return all_chunks

    @staticmethod
    def _split_paragraphs(text: str) -> List[str]:
        # Split by double newline or markdown headers
        parts = re.split(r'\n\s*\n|(?=\n#{1,4}\s+)', text)
        return [p.strip() for p in parts if p.strip()]

    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        # Split by sentence terminators while preserving punctuation
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    @staticmethod
    def _get_overlap_sentences(sentences: List[str], target_overlap_chars: int) -> List[str]:
        overlap = []
        accumulated = 0
        for s in reversed(sentences):
            overlap.insert(0, s)
            accumulated += len(s)
            if accumulated >= target_overlap_chars:
                break
        return overlap

    @staticmethod
    def _detect_section_title(text: str) -> Optional[str]:
        # Look for markdown header pattern
        match = re.search(r'^(?:#+\s*|\[Page\s*\d+\]\s*)(.+)$', text, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return None
