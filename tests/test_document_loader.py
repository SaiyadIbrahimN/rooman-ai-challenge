"""
Unit tests for DocumentLoader (TXT, MD, PDF, CSV, JSON).
"""

import pytest
from pathlib import Path
from src.document_loader import DocumentLoader, Document
from src.config import SOURCES_DIR


def test_load_txt():
    txt_path = SOURCES_DIR / "quantum_computing_breakthrough.txt"
    assert txt_path.exists()
    doc = DocumentLoader.load_file(txt_path)
    assert isinstance(doc, Document)
    assert doc.file_type == "txt"
    assert "Aethelgard-X256" in doc.content
    assert doc.metadata["filename"] == "quantum_computing_breakthrough.txt"


def test_load_markdown():
    md_path = SOURCES_DIR / "ai_scaling_laws_report.md"
    assert md_path.exists()
    doc = DocumentLoader.load_file(md_path)
    assert isinstance(doc, Document)
    assert doc.file_type == "md"
    assert "Chinchilla" in doc.content


def test_load_csv():
    csv_path = SOURCES_DIR / "fintech_quarterly_earnings.csv"
    assert csv_path.exists()
    doc = DocumentLoader.load_file(csv_path)
    assert isinstance(doc, Document)
    assert doc.file_type == "csv"
    assert "Core Payments" in doc.content


def test_load_pdf():
    pdf_path = SOURCES_DIR / "biopharma_clinical_trials.pdf"
    if pdf_path.exists():
        doc = DocumentLoader.load_file(pdf_path)
        assert isinstance(doc, Document)
        assert doc.file_type == "pdf"
        assert len(doc.content) > 50


def test_load_directory():
    docs = DocumentLoader.load_directory(SOURCES_DIR)
    assert len(docs) >= 5
    doc_names = [d.doc_id for d in docs]
    assert "ai_scaling_laws_report.md" in doc_names
    assert "quantum_computing_breakthrough.txt" in doc_names
