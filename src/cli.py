"""
Interactive CLI for OmniCite AI Research Agent.
Provides formatted terminal outputs, citation inspection, interactive sessions, and benchmark execution.
"""

import sys
import os
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text

from src.config import config, SOURCES_DIR, QUESTIONS_DIR, OUTPUTS_DIR
from src.agent import ResearchAgent

app = typer.Typer(help="OmniCite AI — Grounded Research Agent with Claim-Level Citations")
console = Console()


def display_response(res):
    """Renders a formatted response panel with citation stats and grounding breakdown."""
    console.print("\n" + "=" * 80, style="dim cyan")
    
    # Executive Answer Panel
    if res.is_refusal:
        panel_style = "bold yellow"
        title = "[!] Out-of-Scope / Insufficient Evidence Notice"
    else:
        panel_style = "bold green"
        title = f"[OmniCite Research Synthesis] — Provider: {res.provider_used.upper()}"

    console.print(Panel(Markdown(res.answer), title=title, border_style=panel_style))

    # Citations and Grounding Metrics Table
    v = res.validation
    metrics_table = Table(title="[bold]Citation & Grounding Verification Report[/bold]", show_header=True, header_style="bold magenta")
    metrics_table.add_column("Metric", style="cyan")
    metrics_table.add_column("Value", style="bold white")
    metrics_table.add_column("Assessment", style="bold")

    coverage_style = "green" if v.citation_coverage >= 0.7 else ("yellow" if v.citation_coverage >= 0.4 else "red")
    metrics_table.add_row("Citation Coverage", f"{v.citation_coverage * 100:.1f}%", f"[{coverage_style}]{v.cited_claims}/{v.total_claims} claims cited[/{coverage_style}]")
    
    faith_style = "green" if v.faithfulness_score >= 0.8 else ("yellow" if v.faithfulness_score >= 0.5 else "red")
    metrics_table.add_row("Faithfulness Score", f"{v.faithfulness_score * 100:.1f}%", f"[{faith_style}]{v.grounded_citations}/{v.valid_citations} grounded citations[/{faith_style}]")
    
    metrics_table.add_row("Latency", f"{res.execution_time_sec:.2f}s", "[dim]End-to-end execution[/dim]")
    metrics_table.add_row("Active Provider", res.provider_used, "[dim]Configured LLM backend[/dim]")
    console.print(metrics_table)

    # Hallucination Warnings if any
    if v.hallucination_warnings:
        warn_text = "\n".join([f"• {w}" for w in v.hallucination_warnings])
        console.print(Panel(warn_text, title="[bold red]Hallucination & Grounding Alerts[/bold red]", border_style="red"))

    # Retrieved Chunks Table
    if res.retrieved_chunks:
        chunks_table = Table(title="[bold]Retrieved Source Passages (Hybrid BM25 + Dense Search)[/bold]", show_header=True, header_style="bold blue")
        chunks_table.add_column("Rank", style="bold yellow", width=6)
        chunks_table.add_column("Source Tag", style="bold cyan", width=28)
        chunks_table.add_column("Score", style="bold green", width=10)
        chunks_table.add_column("BM25 / Dense", style="dim", width=16)
        chunks_table.add_column("Passage Excerpt", style="white")

        for idx, c in enumerate(res.retrieved_chunks):
            bd = c["breakdown"]
            breakdown_str = f"B:{bd.get('bm25_score', 0):.2f} | D:{bd.get('dense_score', 0):.2f}"
            clean_snippet = c["content"].replace("\n", " ")[:140] + "..."
            chunks_table.add_row(
                f"#{idx+1}",
                c["citation_tag"],
                f"{c['score']:.3f}",
                breakdown_str,
                clean_snippet
            )
        console.print(chunks_table)
    console.print("=" * 80 + "\n", style="dim cyan")


@app.command()
def ask(
    query: str = typer.Argument(..., help="Research question to synthesize"),
    provider: Optional[str] = typer.Option(None, "--provider", "-p", help="LLM Provider: gemini, openai, groq, anthropic, ollama, offline"),
    top_k: int = typer.Option(config.top_k, "--top-k", "-k", help="Number of chunks to retrieve"),
    sources: Optional[str] = typer.Option(None, "--sources", "-s", help="Path to sources directory")
):
    """Ask a single research question with claim-level citations."""
    # Unpack Typer OptionInfo if invoked directly as Python function
    prov_val = provider if isinstance(provider, str) else None
    src_val = sources if isinstance(sources, (str, Path)) else None
    k_val = top_k if isinstance(top_k, int) else config.top_k

    console.print(f"[bold cyan]Initializing OmniCite Agent...[/bold cyan]")
    agent = ResearchAgent(sources_dir=src_val, provider=prov_val, top_k=k_val)
    agent.load_and_index()
    
    console.print(f"[bold yellow]Executing research synthesis for:[/bold yellow] [white]{query}[/white]")
    response = agent.answer(query, top_k=k_val)
    display_response(response)


@app.command()
def interactive(
    provider: Optional[str] = typer.Option(None, "--provider", "-p", help="LLM Provider"),
    sources: Optional[str] = typer.Option(None, "--sources", "-s", help="Path to sources directory")
):
    """Launch interactive REPL research console."""
    prov_val = provider if isinstance(provider, str) else None
    src_val = sources if isinstance(sources, (str, Path)) else None

    console.print(Panel(
        "[bold cyan]OmniCite AI — Interactive Research Console[/bold cyan]\n"
        "Ask questions against the loaded document corpus.\n"
        "Type [bold red]'exit'[/bold red] or [bold red]'quit'[/bold red] to leave.",
        title="ScholarAgent REPL",
        border_style="cyan"
    ))
    agent = ResearchAgent(sources_dir=src_val, provider=prov_val)
    agent.load_and_index()

    while True:
        try:
            query = console.input("\n[bold cyan]Research Question > [/bold cyan]").strip()
            if not query:
                continue
            if query.lower() in ("exit", "quit", "q"):
                console.print("[green]Session ended. Goodbye![/green]")
                break
            
            res = agent.answer(query)
            display_response(res)
        except (KeyboardInterrupt, EOFError):
            console.print("\n[green]Session ended.[/green]")
            break


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host address"),
    port: int = typer.Option(8000, "--port", "-p", help="Port number")
):
    """Launch the Web Application dashboard."""
    import uvicorn
    h_val = host if isinstance(host, str) else "127.0.0.1"
    p_val = port if isinstance(port, int) else 8000
    console.print(f"[bold green]Starting OmniCite Web Dashboard at http://{h_val}:{p_val}[/bold green]")
    uvicorn.run("web_app.main:app", host=h_val, port=p_val, reload=False)


def main():
    app()


if __name__ == "__main__":
    main()
