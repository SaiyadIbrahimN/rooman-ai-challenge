"""
FastAPI Server for OmniCite AI Research Dashboard.
Provides RESTful APIs for query synthesis, document management, and benchmark analytics.
"""

import os
import json
import shutil
from pathlib import Path
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.config import config, SOURCES_DIR, QUESTIONS_DIR, OUTPUTS_DIR
from src.agent import ResearchAgent
from src.evaluate_benchmark import run_benchmark

app = FastAPI(
    title="OmniCite AI — Grounded Research Agent",
    description="Enterprise-grade research agent with claim-level citations and hallucination guard.",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Agent Instance
agent = ResearchAgent()
agent.load_and_index()

WEB_DIR = Path(__file__).resolve().parent
STATIC_DIR = WEB_DIR / "static"
TEMPLATES_DIR = WEB_DIR / "templates"

# Mount static assets
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class QueryRequest(BaseModel):
    query: str
    provider: Optional[str] = None
    top_k: Optional[int] = 5


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    index_path = TEMPLATES_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Template not found")
    with open(index_path, "r", encoding="utf-8") as f:
        return f.read()


@app.post("/api/query")
async def api_query(req: QueryRequest):
    """Executes research query and returns grounded synthesis with citations."""
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    if req.provider and req.provider != agent.llm.provider:
        agent.llm.provider = req.provider

    res = agent.answer(req.query, top_k=req.top_k)
    return res.to_dict()


@app.get("/api/documents")
async def api_get_documents():
    """Returns list of indexed documents with chunk statistics."""
    doc_list = []
    for doc in agent.documents:
        matching_chunks = [c for c in agent.chunks if c.doc_id == doc.doc_id]
        doc_list.append({
            "doc_id": doc.doc_id,
            "title": doc.title,
            "file_type": doc.file_type,
            "size_bytes": doc.metadata.get("size_bytes", 0),
            "chunk_count": len(matching_chunks),
            "path": doc.file_path
        })
    return {
        "total_documents": len(doc_list),
        "total_chunks": len(agent.chunks),
        "documents": doc_list
    }


@app.post("/api/upload")
async def api_upload_document(file: UploadFile = File(...)):
    """Uploads a new document and indexes it into the live agent."""
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    target_path = SOURCES_DIR / file.filename

    with open(target_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        doc, new_chunks = agent.index_document(target_path)
        return {
            "status": "success",
            "message": f"Successfully indexed '{file.filename}' into {len(new_chunks)} chunks.",
            "doc_id": doc.doc_id,
            "chunks_created": len(new_chunks)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse and index document: {str(e)}")


@app.get("/api/benchmark")
async def api_get_benchmark(refresh: bool = False):
    """Returns benchmark results or runs a fresh evaluation pass."""
    json_path = OUTPUTS_DIR / "benchmark_results.json"
    if not json_path.exists() or refresh:
        results = run_benchmark()
        return results
    
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/api/config")
async def api_get_config():
    """Returns current runtime agent configuration."""
    return {
        "active_provider": agent.llm.provider,
        "available_providers": ["offline", "gemini", "openai", "groq", "anthropic", "ollama"],
        "top_k": agent.top_k,
        "chunk_size": agent.chunker.chunk_size,
        "chunk_overlap": agent.chunker.chunk_overlap,
        "bm25_weight": agent.retriever.bm25_weight,
        "dense_weight": agent.retriever.dense_weight,
        "relevance_threshold": agent.retriever.relevance_threshold,
        "total_indexed_docs": len(agent.documents),
        "total_indexed_chunks": len(agent.chunks)
    }
