"""
Unit tests for SemanticChunker.
"""

import pytest
from src.document_loader import Document
from src.chunker import SemanticChunker, Chunk


def test_chunker_basic():
    doc = Document(
        doc_id="test_doc.md",
        title="Test Doc",
        content="This is the first paragraph with some details.\n\nThis is the second paragraph with more facts.\n\nThird paragraph.",
        file_path="/dummy/test_doc.md",
        file_type="md"
    )

    chunker = SemanticChunker(chunk_size=100, chunk_overlap=20)
    chunks = chunker.chunk_document(doc)

    assert len(chunks) >= 2
    for idx, c in enumerate(chunks):
        assert isinstance(c, Chunk)
        assert c.doc_id == "test_doc.md"
        assert c.chunk_id == f"test_doc.md#chunk_{idx + 1}"
        assert c.citation_tag == f"[Doc: test_doc.md, §{idx + 1}]"


def test_chunker_empty_document():
    doc = Document(
        doc_id="empty.txt",
        title="Empty",
        content="",
        file_path="/dummy/empty.txt",
        file_type="txt"
    )
    chunker = SemanticChunker()
    chunks = chunker.chunk_document(doc)
    assert chunks == []
