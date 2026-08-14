"""
Configuration module for OmniCite AI Research Agent.
Loads environment variables with robust defaults and validation.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SOURCES_DIR = DATA_DIR / "sources"
QUESTIONS_DIR = DATA_DIR / "questions"
OUTPUTS_DIR = BASE_DIR / "outputs"

# Load .env if present
load_dotenv(BASE_DIR / ".env")


@dataclass
class AgentConfig:
    # Provider: 'gemini', 'openai', 'groq', 'anthropic', 'ollama', 'offline'
    llm_provider: str = os.getenv("LLM_PROVIDER", "gemini").lower()
    
    # API Keys
    gemini_api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    groq_api_key: Optional[str] = os.getenv("GROQ_API_KEY")
    anthropic_api_key: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    
    # Ollama settings
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3:8b")
    
    # Model overrides
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-20241022")
    
    # Chunking parameters
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "600"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "100"))
    
    # Retrieval parameters
    top_k: int = int(os.getenv("RETRIEVAL_TOP_K", "5"))
    bm25_weight: float = float(os.getenv("HYBRID_BM25_WEIGHT", "0.45"))
    dense_weight: float = float(os.getenv("HYBRID_DENSE_WEIGHT", "0.55"))
    relevance_threshold: float = float(os.getenv("RELEVANCE_THRESHOLD", "0.15"))
    
    # Anti-hallucination / Grounding
    strict_grounding: bool = True
    min_citation_coverage: float = 0.5
    
    # Server settings
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))

    def get_active_provider(self) -> str:
        """Returns the effective active provider based on availability of keys."""
        if self.llm_provider == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.llm_provider == "openai" and self.openai_api_key:
            return "openai"
        if self.llm_provider == "groq" and self.groq_api_key:
            return "groq"
        if self.llm_provider == "anthropic" and self.anthropic_api_key:
            return "anthropic"
        if self.llm_provider == "ollama":
            return "ollama"
        if self.llm_provider == "offline":
            return "offline"
        
        # Auto-detect available key if primary selected key is empty
        if self.gemini_api_key:
            return "gemini"
        if self.groq_api_key:
            return "groq"
        if self.openai_api_key:
            return "openai"
        if self.anthropic_api_key:
            return "anthropic"
            
        # Default zero-config fallback to offline mode for foolproof evaluation
        return "offline"


# Global singleton instance
config = AgentConfig()
