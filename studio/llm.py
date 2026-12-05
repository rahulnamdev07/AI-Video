"""Thin wrapper around the Claude API: one function that runs one agent."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
MODEL = os.environ.get("AI_VIDEO_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("AI_VIDEO_EFFORT", "high")


class AgentError(RuntimeError):
    pass


def load_prompt(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


class Agent:
    """Runs a role prompt against Claude, or against canned output in dry-run mode."""

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.client = None
        if not dry_run:
            import anthropic

            self.client = anthropic.Anthropic()

    def run(self, role: str, task: str, story_bible: str = "") -> str:
        if self.dry_run:
            from .dry_run import canned_output

            return canned_output(role, task)

        content = f"STORY BIBLE:\n{story_bible or '(not written yet)'}\n\nTASK:\n{task}"
        response = self.client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # retries on a fallback model if a request is declined
            output_config={"effort": EFFORT},
            system=load_prompt(role),
            messages=[{"role": "user", "content": content}],
        )
        if response.stop_reason == "refusal":
            raise AgentError(f"{role}: request declined. Revise the idea or task and retry.")
        if response.stop_reason == "max_tokens":
            raise AgentError(f"{role}: output hit max_tokens. Shorten the task and retry.")
        return "".join(b.text for b in response.content if b.type == "text").strip()

    def run_json(self, role: str, task: str, story_bible: str = ""):
        """Run an agent whose prompt asks for JSON; retry once if the JSON doesn't parse."""
        text = self.run(role, task, story_bible)
        try:
            return parse_json(text)
        except ValueError:
            retry = task + "\n\nYour last reply was not valid JSON. Reply with the JSON only."
            return parse_json(self.run(role, retry, story_bible))


def parse_json(text: str):
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start = min((i for i in (text.find("{"), text.find("[")) if i != -1), default=-1)
    if start == -1:
        raise ValueError("no JSON found")
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[start:])
        return obj
    except json.JSONDecodeError as e:
        raise ValueError(str(e)) from e
