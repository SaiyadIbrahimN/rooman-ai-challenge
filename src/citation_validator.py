"""
Citation Validator and Anti-Hallucination Grounding Checker.
Verifies claim-level citations against source passages, measures token overlap,
and detects ungrounded or hallucinated claims.
"""

import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Set, Tuple, Optional
from src.chunker import Chunk
from src.retrieval.bm25 import tokenize


@dataclass
class VerifiedCitation:
    tag: str                        # e.g. "[Doc: ai_scaling_laws.md, §1]"
    doc_id: str                     # e.g. "ai_scaling_laws.md"
    section_index: int              # e.g. 1
    associated_claim: str           # The sentence/claim before the citation
    matching_chunk_id: Optional[str]
    is_valid_reference: bool        # Did the doc & section actually exist in retrieved context?
    grounding_score: float          # Overlap ratio between claim and source chunk text (0.0 - 1.0)
    is_grounded: bool               # Pass threshold?


@dataclass
class ValidationReport:
    total_claims: int
    cited_claims: int
    valid_citations: int
    grounded_citations: int
    citation_coverage: float        # cited_claims / total_claims
    faithfulness_score: float       # grounded_citations / max(valid_citations, 1)
    citations: List[VerifiedCitation] = field(default_factory=list)
    hallucination_warnings: List[str] = field(default_factory=list)
    out_of_scope_detected: bool = False


class CitationValidator:
    """Rigorously validates and grades citations in the synthesized text."""

    CITATION_PATTERN = re.compile(r'\[Doc:\s*([a-zA-Z0-9_.-]+),\s*§\s*(\d+)\]', re.IGNORECASE)

    @classmethod
    def validate(
        cls,
        synthesized_text: str,
        retrieved_chunks: List[Tuple[Chunk, float, Dict[str, Any]]]
    ) -> ValidationReport:
        # Check if model declared out-of-scope / unsupported
        lower_text = synthesized_text.lower()
        is_refusal = any(phrase in lower_text for phrase in [
            "do not contain information",
            "does not contain information",
            "no relevant passages",
            "insufficient evidence",
            "outside the scope",
            "could not be found in the provided"
        ])

        if is_refusal:
            return ValidationReport(
                total_claims=1,
                cited_claims=0,
                valid_citations=0,
                grounded_citations=0,
                citation_coverage=1.0,
                faithfulness_score=1.0,
                citations=[],
                hallucination_warnings=[],
                out_of_scope_detected=True
            )

        # Build chunk lookup map by (doc_id, chunk_index+1) and chunk_id
        chunk_map: Dict[Tuple[str, int], Chunk] = {}
        for chunk, _, _ in retrieved_chunks:
            chunk_map[(chunk.doc_id.lower(), chunk.chunk_index + 1)] = chunk

        # Split text into bullet items or factual statements
        lines = synthesized_text.split("\n")
        sentences: List[str] = []
        in_findings_section = False

        for line in lines:
            line_strip = line.strip()
            if not line_strip:
                continue
            if "### Synthesized Findings" in line_strip or "### Findings" in line_strip or "### Analysis" in line_strip:
                in_findings_section = True
                continue
            if "### Sources Cited" in line_strip or "### Sources Inspected" in line_strip:
                in_findings_section = False
                break
            if line_strip.startswith("###") or line_strip.startswith("##") or line_strip.startswith("|"):
                continue
            if "Based on" in line_strip and "Executive Summary" in synthesized_text:
                continue

            if line_strip.startswith("- ") or line_strip.startswith("* "):
                line_strip = line_strip[2:]
            
            if len(line_strip) > 20 and not line_strip.startswith("#"):
                sentences.append(line_strip)

        if not sentences:
            # Fallback if no specific format detected
            for line in lines:
                ls = line.strip()
                if len(ls) > 20 and not ls.startswith("#") and "Sources Cited" not in ls:
                    sentences.append(ls)

        verified_citations: List[VerifiedCitation] = []
        warnings: List[str] = []
        total_claims_count = len(sentences) if sentences else 1
        cited_claims_count = 0

        for sentence in sentences:
            citations_in_sent = cls.CITATION_PATTERN.findall(sentence)
            if citations_in_sent:
                cited_claims_count += 1
                clean_claim = cls.CITATION_PATTERN.sub("", sentence).strip()
                claim_tokens = set(tokenize(clean_claim))

                for doc_id, sec_str in citations_in_sent:
                    sec_idx = int(sec_str)
                    tag = f"[Doc: {doc_id}, §{sec_idx}]"
                    lookup_key = (doc_id.lower(), sec_idx)

                    if lookup_key in chunk_map:
                        matching_chunk = chunk_map[lookup_key]
                        chunk_tokens = set(tokenize(matching_chunk.content))
                        
                        # Calculate token grounding score
                        overlap = claim_tokens.intersection(chunk_tokens)
                        grounding_score = len(overlap) / max(len(claim_tokens), 1) if claim_tokens else 1.0
                        is_grounded = grounding_score >= 0.20 or len(overlap) >= 3

                        if not is_grounded:
                            warnings.append(
                                f"Low grounding confidence for citation {tag} on claim: \"{clean_claim[:80]}...\" (Overlap score: {grounding_score:.2f})"
                            )

                        verified_citations.append(VerifiedCitation(
                            tag=tag,
                            doc_id=doc_id,
                            section_index=sec_idx,
                            associated_claim=clean_claim,
                            matching_chunk_id=matching_chunk.chunk_id,
                            is_valid_reference=True,
                            grounding_score=round(grounding_score, 3),
                            is_grounded=is_grounded
                        ))
                    else:
                        warnings.append(f"Invalid or fabricated citation reference: {tag} (Not found in retrieved context).")
                        verified_citations.append(VerifiedCitation(
                            tag=tag,
                            doc_id=doc_id,
                            section_index=sec_idx,
                            associated_claim=clean_claim,
                            matching_chunk_id=None,
                            is_valid_reference=False,
                            grounding_score=0.0,
                            is_grounded=False
                        ))

        valid_count = sum(1 for c in verified_citations if c.is_valid_reference)
        grounded_count = sum(1 for c in verified_citations if c.is_grounded)
        
        coverage = round(cited_claims_count / max(total_claims_count, 1), 3)
        faithfulness = round(grounded_count / max(valid_count, 1), 3) if valid_count > 0 else 0.0

        return ValidationReport(
            total_claims=total_claims_count,
            cited_claims=cited_claims_count,
            valid_citations=valid_count,
            grounded_citations=grounded_count,
            citation_coverage=min(coverage, 1.0),
            faithfulness_score=faithfulness,
            citations=verified_citations,
            hallucination_warnings=warnings,
            out_of_scope_detected=False
        )
