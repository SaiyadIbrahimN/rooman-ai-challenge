"""
Integration tests for ResearchAgent in offline mode.
"""

import pytest
from src.agent import ResearchAgent
from src.config import SOURCES_DIR


@pytest.fixture(scope="module")
def agent():
    a = ResearchAgent(sources_dir=SOURCES_DIR, provider="offline")
    a.load_and_index()
    return a


def test_agent_answers_factual_query(agent):
    res = agent.answer("What is the Chinchilla optimal ratio in the AI scaling report?")
    assert res is not None
    assert not res.is_refusal
    assert len(res.retrieved_chunks) > 0
    assert res.validation.faithfulness_score >= 0.8
    assert "ai_scaling_laws_report.md" in [c["doc_id"] for c in res.retrieved_chunks]


def test_agent_answers_quantum_query(agent):
    res = agent.answer("What gate fidelity was achieved for two-qubit Rydberg gates?")
    assert not res.is_refusal
    assert "99.85%" in res.answer or len(res.validation.citations) > 0
