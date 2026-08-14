"""
Benchmark Evaluation Suite for OmniCite AI Research Agent.
Executes standard evaluation against curated multi-domain question set,
computes precision, citation faithfulness, refusal accuracy, and exports reports.
"""

import json
import time
from pathlib import Path
from typing import List, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.config import QUESTIONS_DIR, OUTPUTS_DIR, SOURCES_DIR
from src.agent import ResearchAgent

console = Console()


def run_benchmark(
    questions_file: Path = QUESTIONS_DIR / "benchmark_questions.json",
    output_dir: Path = OUTPUTS_DIR,
    provider: str = "offline"
) -> Dict[str, Any]:
    """Runs all benchmark questions and exports comprehensive reports."""
    console.print(Panel(
        f"[bold cyan]Running OmniCite Agent Benchmark Suite[/bold cyan]\n"
        f"Corpus: {SOURCES_DIR}\n"
        f"Questions: {questions_file}\n"
        f"Provider Mode: {provider.upper()}",
        border_style="cyan"
    ))

    output_dir.mkdir(parents=True, exist_ok=True)
    sample_answers_dir = output_dir / "sample_answers"
    sample_answers_dir.mkdir(parents=True, exist_ok=True)

    with open(questions_file, "r", encoding="utf-8") as f:
        questions = json.load(f)

    agent = ResearchAgent(sources_dir=SOURCES_DIR, provider=provider)
    agent.load_and_index()

    results = []
    total_latency = 0.0
    faithfulness_scores = []
    coverage_scores = []
    refusal_correct = 0
    total_refusal_cases = 0

    table = Table(title="OmniCite Benchmark Execution Progress", show_header=True, header_style="bold magenta")
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Category", style="yellow", width=22)
    table.add_column("Question", style="white", width=40)
    table.add_column("Coverage", style="bold green", width=10)
    table.add_column("Faithfulness", style="bold green", width=12)
    table.add_column("Citations", style="bold blue", width=10)
    table.add_column("Status", style="bold", width=10)

    for item in questions:
        q_id = item["id"]
        q_text = item["question"]
        q_cat = item["category"]
        should_refuse = item.get("should_refuse", False)

        res = agent.answer(q_text)
        total_latency += res.execution_time_sec

        val = res.validation
        is_refusal = res.is_refusal

        # Track metrics
        if should_refuse:
            total_refusal_cases += 1
            if is_refusal:
                refusal_correct += 1
                status = "[green]REFUSED OK[/green]"
            else:
                status = "[red]FALSE ACC[/red]"
        else:
            faithfulness_scores.append(val.faithfulness_score)
            coverage_scores.append(val.citation_coverage)
            status = "[green]GROUNDED[/green]" if val.faithfulness_score >= 0.7 else "[yellow]PARTIAL[/yellow]"

        row_data = {
            "id": q_id,
            "category": q_cat,
            "question": q_text,
            "target_doc": item.get("target_doc"),
            "expected_snippet": item.get("expected_answer_snippet"),
            "should_refuse": should_refuse,
            "actual_refusal": is_refusal,
            "status": "PASS" if (should_refuse == is_refusal) else "WARN",
            "citation_coverage": val.citation_coverage,
            "faithfulness_score": val.faithfulness_score,
            "total_citations": len(val.citations),
            "valid_citations": val.valid_citations,
            "grounded_citations": val.grounded_citations,
            "execution_time_sec": round(res.execution_time_sec, 3),
            "answer": res.answer,
            "hallucination_warnings": val.hallucination_warnings,
            "retrieved_sources": [
                {
                    "chunk_id": c["chunk_id"],
                    "citation_tag": c["citation_tag"],
                    "score": c["score"]
                }
                for c in res.retrieved_chunks
            ]
        }
        results.append(row_data)

        table.add_row(
            q_id,
            q_cat,
            q_text[:38] + "...",
            f"{val.citation_coverage * 100:.0f}%",
            f"{val.faithfulness_score * 100:.0f}%",
            str(len(val.citations)),
            status
        )

        # Save individual markdown answer
        answer_file = sample_answers_dir / f"{q_id.lower()}_answer.md"
        with open(answer_file, "w", encoding="utf-8") as af:
            af.write(f"# Benchmark Question {q_id}\n\n")
            af.write(f"**Category**: {q_cat}  \n")
            af.write(f"**Question**: {q_text}  \n\n")
            af.write(f"## Synthesized Output\n\n{res.answer}\n\n")
            af.write(f"## Verification Details\n\n")
            af.write(f"- **Citation Coverage**: {val.citation_coverage * 100:.1f}%\n")
            af.write(f"- **Faithfulness Score**: {val.faithfulness_score * 100:.1f}%\n")
            af.write(f"- **Execution Latency**: {res.execution_time_sec:.3f}s\n")

    console.print(table)

    # Compute aggregates
    avg_faithfulness = (sum(faithfulness_scores) / len(faithfulness_scores)) if faithfulness_scores else 1.0
    avg_coverage = (sum(coverage_scores) / len(coverage_scores)) if coverage_scores else 1.0
    refusal_accuracy = (refusal_correct / total_refusal_cases) if total_refusal_cases > 0 else 1.0
    avg_latency = total_latency / len(questions)

    summary = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_questions": len(questions),
        "avg_citation_faithfulness_pct": round(avg_faithfulness * 100, 2),
        "avg_citation_coverage_pct": round(avg_coverage * 100, 2),
        "refusal_accuracy_pct": round(refusal_accuracy * 100, 2),
        "avg_latency_seconds": round(avg_latency, 3),
        "provider_evaluated": provider,
        "results": results
    }

    # Save benchmark JSON
    json_path = output_dir / "benchmark_results.json"
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(summary, jf, indent=2)

    # Save benchmark Markdown
    md_path = output_dir / "benchmark_results.md"
    generate_markdown_report(summary, md_path)

    console.print(Panel(
        f"[bold green]Benchmark Completed Successfully![/bold green]\n\n"
        f"• Average Citation Faithfulness: [bold white]{avg_faithfulness * 100:.1f}%[/bold white]\n"
        f"• Average Citation Coverage: [bold white]{avg_coverage * 100:.1f}%[/bold white]\n"
        f"• Negative Refusal Accuracy: [bold white]{refusal_accuracy * 100:.1f}%[/bold white]\n"
        f"• Average Latency: [bold white]{avg_latency:.3f}s[/bold white]\n\n"
        f"Reports saved to:\n- {json_path}\n- {md_path}\n- {sample_answers_dir}",
        border_style="green",
        title="Benchmark Summary"
    ))

    return summary


def generate_markdown_report(summary: Dict[str, Any], output_path: Path):
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("# OmniCite AI Research Agent — Benchmark Evaluation Report\n\n")
        f.write(f"**Execution Timestamp**: {summary['timestamp']}  \n")
        f.write(f"**Provider**: `{summary['provider_evaluated'].upper()}`  \n")
        f.write(f"**Total Questions Evaluated**: {summary['total_questions']}  \n\n")
        
        f.write("## Executive Scorecard\n\n")
        f.write("| Metric | Score | Target Standard |\n")
        f.write("| :--- | :--- | :--- |\n")
        f.write(f"| **Citation Faithfulness** | **{summary['avg_citation_faithfulness_pct']}%** | > 85% Grounded |\n")
        f.write(f"| **Citation Coverage** | **{summary['avg_citation_coverage_pct']}%** | > 80% Claims Cited |\n")
        f.write(f"| **Negative Query Refusal** | **{summary['refusal_accuracy_pct']}%** | 100% Zero-Hallucination |\n")
        f.write(f"| **Average Execution Latency** | **{summary['avg_latency_seconds']}s** | < 2.0s |\n\n")

        f.write("## Question-by-Question Evaluation Breakdown\n\n")
        f.write("| ID | Category | Question | Target Doc | Faithfulness | Coverage | Status |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n")
        
        for r in summary["results"]:
            status_badge = "PASS" if r["status"] == "PASS" else "WARN"
            f.write(
                f"| `{r['id']}` | {r['category']} | {r['question']} | `{r['target_doc']}` | "
                f"{r['faithfulness_score']*100:.0f}% | {r['citation_coverage']*100:.0f}% | **{status_badge}** |\n"
            )

        f.write("\n## Detailed Question Syntheses\n\n")
        for r in summary["results"]:
            f.write(f"### Question `{r['id']}`: {r['question']}\n\n")
            f.write(f"**Category**: {r['category']} | **Expected**: *{r['expected_snippet']}*\n\n")
            f.write(f"```markdown\n{r['answer']}\n```\n\n")
            f.write(f"**Retrieved Chunks**: {', '.join([c['citation_tag'] for c in r['retrieved_sources']])}\n\n")
            f.write("---\n\n")


if __name__ == "__main__":
    run_benchmark()
