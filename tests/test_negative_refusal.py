"""
Tests for Negative Query Refusal and Anti-Hallucination Guard.
"""

import pytest
from src.agent import ResearchAgent
from src.config import SOURCES_DIR


@pytest.fixture(scope="module")
def agent():
    a = ResearchAgent(sources_dir=SOURCES_DIR, provider="offline")
    a.load_and_index()
    return a


def test_refuse_unrelated_automotive_query(agent):
    res = agent.answer("What were the sales figures for Tesla Model Y in Europe during 2024?")
    assert res.is_refusal
    assert "do not contain information" in res.answer


def test_refuse_astronomy_query(agent):
    res = agent.answer("How does James Webb Space Telescope calibrate its near-infrared spectrograph?")
    assert res.is_refusal
    assert "do not contain information" in res.answer


def test_refuse_pediatric_medication_query(agent):
    res = agent.answer("What is the recommended dosage of ibuprofen for pediatric fever?")
    assert res.is_refusal
    assert "do not contain information" in res.answer
