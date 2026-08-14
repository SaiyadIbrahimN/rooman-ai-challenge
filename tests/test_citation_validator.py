"""
Unit tests for CitationValidator.
"""

import pytest
from src.chunker import Chunk
from src.citation_validator import CitationValidator


def test_validate_grounded_citation():
    chunk = Chunk(
        chunk_id="report.md#chunk_1",
        doc_id="report.md",
        doc_title="Report",
        content="The model reached 94.2% test accuracy on MMLU benchmark.",
        chunk_index=0
    )
    retrieved = [(chunk, 0.9, {"bm25_score": 0.9, "dense_score": 0.9})]

    synthesized = (
        "### Synthesized Findings\n\n"
        "- The model reached 94.2% test accuracy on MMLU benchmark. [Doc: report.md, §1]\n\n"
        "### Sources Cited\n"
        "- report.md"
    )

    report = CitationValidator.validate(synthesized, retrieved)
    assert report.total_claims >= 1
    assert report.valid_citations == 1
    assert report.grounded_citations == 1
    assert report.faithfulness_score == 1.0
    assert len(report.hallucination_warnings) == 0


def test_validate_fabricated_citation():
    chunk = Chunk(
        chunk_id="report.md#chunk_1",
        doc_id="report.md",
        doc_title="Report",
        content="The model reached 94.2% test accuracy.",
        chunk_index=0
    )
    retrieved = [(chunk, 0.9, {})]

    # Reference nonexistent document
    synthesized = (
        "### Synthesized Findings\n\n"
        "- The system was tested on Mars rover telemetry. [Doc: nonexistent_doc.pdf, §1]\n"
    )

    report = CitationValidator.validate(synthesized, retrieved)
    assert report.valid_citations == 0
    assert len(report.hallucination_warnings) >= 1
