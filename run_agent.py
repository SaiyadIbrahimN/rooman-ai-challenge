#!/usr/bin/env python3
"""
Root entrypoint for running the OmniCite Research Agent.
Supports CLI query, interactive mode, web UI server, and benchmark evaluation.

Usage:
  python run_agent.py "What is the Chinchilla optimal ratio?"
  python run_agent.py --interactive
  python run_agent.py --serve
  python run_agent.py --benchmark
"""

import sys
import os
from pathlib import Path

# Ensure root directory is on Python path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.cli import app
import typer

if __name__ == "__main__":
    if len(sys.argv) == 1:
        # Default with no args: launch interactive mode
        from src.cli import interactive
        interactive()
    elif len(sys.argv) == 2 and not sys.argv[1].startswith("-"):
        # Direct query string argument: e.g. python run_agent.py "query"
        from src.cli import ask
        ask(query=sys.argv[1])
    elif "--benchmark" in sys.argv or "-b" in sys.argv:
        from src.evaluate_benchmark import run_benchmark
        run_benchmark()
    elif "--interactive" in sys.argv or "-i" in sys.argv:
        from src.cli import interactive
        interactive()
    elif "--serve" in sys.argv or "-s" in sys.argv:
        from src.cli import serve
        serve()
    else:
        app()
