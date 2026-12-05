"""CLI:  python -m studio "your one-line idea" """

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .llm import Agent, AgentError
from .pipeline import Stopped, Studio, run_dir


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="studio", description="Multi-agent AI film studio powered by Claude.")
    p.add_argument("idea", nargs="?", help="one-line idea for your reel")
    p.add_argument("--idea-file", type=Path, help="read the idea from a text file instead")
    p.add_argument("--seconds", type=int, default=30, help="target reel length (default 30)")
    p.add_argument("--out", type=Path, default=Path("runs"), help="where to save outputs (default ./runs)")
    p.add_argument("--auto-approve", action="store_true", help="skip the human gates (not recommended)")
    p.add_argument("--dry-run", action="store_true", help="run the full pipeline offline with canned outputs, no API calls")
    args = p.parse_args()

    idea = args.idea_file.read_text(encoding="utf-8").strip() if args.idea_file else args.idea
    if not idea:
        p.error("give an idea, e.g. python -m studio \"a woman opens a letter from 30 years ago\"")

    studio = Studio(Agent(dry_run=args.dry_run), run_dir(args.out, idea), args.auto_approve, args.seconds)
    try:
        studio.run(idea)
    except Stopped as s:
        print(f"\nStopped at gate: {s}. Everything approved so far is saved in {studio.out}")
        return 1
    except AgentError as e:
        print(f"\nAgent error: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
