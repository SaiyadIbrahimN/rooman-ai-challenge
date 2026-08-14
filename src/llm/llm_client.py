"""
Multi-provider LLM Client abstraction.
Supports Google Gemini, OpenAI, Groq, Anthropic, Ollama, and a fully deterministic Offline Synthesizer.
"""

import os
import json
import re
from typing import List, Dict, Any, Optional, Tuple
from src.config import config
from src.chunker import Chunk
from src.retrieval.bm25 import tokenize


SYSTEM_PROMPT = """You are OmniCite AI, an elite AI Research Associate designed for factual synthesis with strict source grounding.

YOUR CORE OBJECTIVE:
Synthesize a comprehensive, clear, and objective answer to the user's research question using ONLY the provided source passages.

STRICT CITATION PROTOCOL:
1. Every factual statement, number, percentage, claim, or conclusion MUST be explicitly attributed with an inline bracketed citation matching the source tag, for example: `[Doc: filename.md, §1]`.
2. Do NOT invent, assume, or extrapolate facts outside the provided passages.
3. If the provided sources do NOT contain enough information to answer the question or if the question is out of scope, you MUST explicitly state: "The provided source documents do not contain information regarding [topic]." List what specific aspects could not be found.
4. Keep citations attached directly to the specific claim: e.g., "The model achieved an accuracy of 94.2% [Doc: report.md, §2] while latency was reduced by 35% [Doc: benchmark.pdf, §4]."
5. At the end of your response, provide a structured "### Sources Cited" list referencing each cited document and chunk section.
"""


class OfflineSynthesizer:
    """
    Deterministic rule-based extractor and synthesizer for offline zero-config operation.
    Enables instant reproducible evaluation without requiring external API keys.
    """

    @staticmethod
    def synthesize(query: str, retrieved_chunks: List[Tuple[Chunk, float, Dict[str, Any]]]) -> str:
        # Extract meaningful domain query tokens (excluding structural question framing words)
        framing_words = {
            "what", "were", "where", "which", "when", "why", "how", "does", "did", "is", "are", 
            "the", "in", "of", "and", "to", "for", "with", "according", "provided", "documents", 
            "report", "matrix", "study", "trial", "across", "both", "from", "its"
        }
        query_words = [t for t in tokenize(query) if t not in framing_words]
        
        # Check if query has critical entity terms that exist in the corpus
        corpus_matched_terms = set()
        for chunk, _, _ in retrieved_chunks:
            chunk_tokens = set(tokenize(chunk.content + " " + chunk.doc_title))
            for qw in query_words:
                if qw in chunk_tokens:
                    corpus_matched_terms.add(qw)

        term_coverage = len(corpus_matched_terms) / max(len(query_words), 1) if query_words else 1.0

        # Out-of-scope refusal trigger: require genuine semantic presence in corpus
        is_insufficient = (
            not retrieved_chunks 
            or term_coverage < 0.30 
            or len(corpus_matched_terms) <= 1
            or (retrieved_chunks and retrieved_chunks[0][1] < 0.12)
        )

        if is_insufficient:
            return (
                f"### Analysis & Findings\n\n"
                f"**Notice: Insufficient Evidence in Sources**\n\n"
                f"The provided source documents do not contain information regarding '{query}'.\n"
                f"No relevant passages were found matching this topic within the indexed corpus.\n\n"
                f"### Sources Inspected\n"
                f"- No matching documents exceeded the relevance threshold in the indexed repository."
            )

        extracted_points = []
        sources_cited = set()

        for chunk, score, breakdown in retrieved_chunks:
            # Clean text of markdown headers and section titles before splitting
            clean_chunk_text = re.sub(r'#{1,6}\s*', '', chunk.content)
            clean_chunk_text = re.sub(r'\n+', ' ', clean_chunk_text)
            sentences = re.split(r'(?<=[.!?])\s+', clean_chunk_text.strip())
            
            for sent in sentences:
                sent_clean = sent.strip()
                if not sent_clean or len(sent_clean) < 25:
                    continue
                if sent_clean.startswith("|"):
                    continue

                sent_words = set(tokenize(sent_clean))
                overlap = set(query_words).intersection(sent_words)

                if len(overlap) >= 1 or score >= 0.45:
                    citation = chunk.citation_tag
                    sources_cited.add((chunk.doc_id, chunk.chunk_index + 1, chunk.doc_title))
                    # Avoid adding duplicate text
                    if not any(sent_clean in pt for pt in extracted_points):
                        extracted_points.append(f"{sent_clean} {citation}")

        if not extracted_points and retrieved_chunks:
            top_chunk = retrieved_chunks[0][0]
            sources_cited.add((top_chunk.doc_id, top_chunk.chunk_index + 1, top_chunk.doc_title))
            clean_text = re.sub(r'#{1,6}\s*', '', top_chunk.content).strip()
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', clean_text) if len(s.strip()) > 20]
            first_sent = sentences[0] if sentences else clean_text[:150]
            extracted_points.append(f"{first_sent} {top_chunk.citation_tag}")

        findings_text = "\n\n".join([f"- {pt}" for pt in extracted_points[:5]])
        
        sources_list_md = "\n".join([
            f"- **{doc_id}** (§{sec}) — *{title}*"
            for doc_id, sec, title in sorted(sources_cited)
        ])

        return (
            f"### Executive Summary\n\n"
            f"Based on verified passages from the indexed corpus, here are the findings for: *\"{query}\"*\n\n"
            f"### Synthesized Findings\n\n"
            f"{findings_text}\n\n"
            f"### Sources Cited\n"
            f"{sources_list_md}"
        )


class LLMClient:
    """Unified LLM Client supporting multiple providers with automatic fallbacks."""

    def __init__(self, provider: Optional[str] = None):
        self.provider = provider or config.get_active_provider()

    def generate_research_synthesis(
        self,
        query: str,
        retrieved_chunks: List[Tuple[Chunk, float, Dict[str, Any]]]
    ) -> str:
        """Synthesizes answer with claim-level citations from retrieved chunks."""
        if self.provider == "offline" or not retrieved_chunks:
            return OfflineSynthesizer.synthesize(query, retrieved_chunks)

        # Assemble prompt context
        context_blocks = []
        for idx, (chunk, score, _) in enumerate(retrieved_chunks):
            context_blocks.append(
                f"--- SOURCE PASSAGE {idx+1} ---\n"
                f"Citation Anchor: {chunk.citation_tag}\n"
                f"Document: {chunk.doc_id}\n"
                f"Section: {chunk.section_title or 'General'}\n"
                f"Content:\n{chunk.content}\n"
            )

        context_text = "\n".join(context_blocks)

        user_prompt = f"""RESEARCH QUESTION:
{query}

RETRIEVED SOURCE PASSAGES:
{context_text}

INSTRUCTIONS:
Synthesize a direct, grounded answer to the research question using only the passages above. 
Append the citation anchor (e.g. `[Doc: filename.ext, §1]`) directly after every single factual sentence or claim.
If the passages do not contain sufficient facts to answer the question, state that clearly without guessing.
"""

        try:
            if self.provider == "gemini":
                return self._call_gemini(user_prompt)
            elif self.provider == "openai":
                return self._call_openai(user_prompt)
            elif self.provider == "groq":
                return self._call_groq(user_prompt)
            elif self.provider == "anthropic":
                return self._call_anthropic(user_prompt)
            elif self.provider == "ollama":
                return self._call_ollama(user_prompt)
            else:
                return OfflineSynthesizer.synthesize(query, retrieved_chunks)
        except Exception as e:
            print(f"[LLM Client Warning] Provider '{self.provider}' failed: {e}. Falling back to Offline Synthesizer.")
            return OfflineSynthesizer.synthesize(query, retrieved_chunks)

    def _call_gemini(self, user_prompt: str) -> str:
        import google.generativeai as genai
        genai.configure(api_key=config.gemini_api_key)
        model = genai.GenerativeModel(
            model_name=config.gemini_model,
            system_instruction=SYSTEM_PROMPT
        )
        response = model.generate_content(user_prompt)
        return response.text.strip()

    def _call_openai(self, user_prompt: str) -> str:
        from openai import OpenAI
        client = OpenAI(api_key=config.openai_api_key)
        response = client.chat.completions.create(
            model=config.openai_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1
        )
        return response.choices[0].message.content.strip()

    def _call_groq(self, user_prompt: str) -> str:
        from groq import Groq
        client = Groq(api_key=config.groq_api_key)
        response = client.chat.completions.create(
            model=config.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1
        )
        return response.choices[0].message.content.strip()

    def _call_anthropic(self, user_prompt: str) -> str:
        from anthropic import Anthropic
        client = Anthropic(api_key=config.anthropic_api_key)
        response = client.messages.create(
            model=config.anthropic_model,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
            max_tokens=2048,
            temperature=0.1
        )
        return response.content[0].text.strip()

    def _call_ollama(self, user_prompt: str) -> str:
        import requests
        url = f"{config.ollama_base_url}/api/chat"
        payload = {
            "model": config.ollama_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False,
            "options": {"temperature": 0.1}
        }
        res = requests.post(url, json=payload, timeout=60)
        res.raise_for_status()
        return res.json()["message"]["content"].strip()
