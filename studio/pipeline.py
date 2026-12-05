"""The multi-agent film studio: five agents, a shared Story Bible, three human gates."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from . import bible as sb
from .llm import Agent

CRITERIA = ("hook", "continuity", "story", "emotion", "feasibility")
PASS_SCORE = 7          # every criterion must score at least this
MAX_CRITIC_ROUNDS = 2   # automatic revisions before the shots reach you


class Stopped(Exception):
    """The director stopped the run at a gate."""


class Studio:
    def __init__(self, agent: Agent, out_dir: Path, auto_approve: bool = False, reel_seconds: int = 30):
        self.agent = agent
        self.out = out_dir
        self.auto_approve = auto_approve
        self.reel_seconds = reel_seconds
        self.out.mkdir(parents=True, exist_ok=True)

    # ---------- helpers ----------
    def save(self, name: str, data) -> None:
        path = self.out / name
        if isinstance(data, str):
            path.write_text(data, encoding="utf-8")
        else:
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def log(self, msg: str) -> None:
        print(f"\n🎬 {msg}")

    def gate(self, stage: str, preview: str) -> str | None:
        """Human Director checkpoint. Returns None to approve, or feedback to redirect."""
        print(f"\n{'=' * 70}\n👤 GATE: {stage}\n{'=' * 70}\n{preview}\n")
        if self.auto_approve:
            print("(auto-approved)")
            return None
        while True:
            choice = input("[a]pprove · [r]edirect with feedback · [q]uit > ").strip().lower()
            if choice in ("a", "approve", ""):
                return None
            if choice in ("q", "quit"):
                raise Stopped(stage)
            if choice in ("r", "redirect"):
                feedback = input("What should change? > ").strip()
                if feedback:
                    return feedback

    # ---------- stages ----------
    def story(self, idea: str) -> str:
        task = f"Idea for a {self.reel_seconds}-second reel:\n{idea}"
        while True:
            self.log("Story Agent is shaping the idea…")
            story = self.agent.run("story", task)
            feedback = self.gate("1 · STORY — is this worth making?", story)
            if feedback is None:
                self.save("01_story.md", story)
                return story
            task += f"\n\nPrevious draft:\n{story}\n\nDirector's feedback: {feedback}"

    def script_and_bible(self, story: str) -> tuple[str, dict]:
        self.log("Screenwriter Agent is writing the script…")
        script = self.agent.run("screenwriter", f"Story:\n{story}\n\nReel length: {self.reel_seconds} seconds.")
        self.save("02_script.md", script)

        task = f"Script:\n{script}"
        while True:
            self.log("Building the Story Bible…")
            bible = self.agent.run_json("bible", task)
            problems = sb.validate(bible)
            if problems:
                self.log("Story Bible incomplete, asking for a fix: " + "; ".join(problems))
                task = f"Script:\n{script}\n\nYour last bible had these problems: {problems}. Fix them."
                continue
            feedback = self.gate("2 · STORY BIBLE — right characters and look?", sb.to_text(bible))
            if feedback is None:
                self.save("03_story_bible.json", bible)
                return script, bible
            task = f"Script:\n{script}\n\nPrevious bible:\n{sb.to_text(bible)}\n\nDirector's feedback: {feedback}"

    def shots(self, script: str, bible: dict) -> list[dict]:
        bible_text = sb.to_text(bible)
        task = f"Script:\n{script}\n\nTarget: a {self.reel_seconds}-second reel."
        while True:
            shots = self._plan_with_critic(task, bible_text)
            feedback = self.gate("3 · SHOTS — does this sequence feel right?", _shots_preview(shots, self.critic_report))
            if feedback is None:
                self.save("04_shots.json", shots)
                return shots
            task += f"\n\nPrevious shot list:\n{json.dumps(shots, indent=2)}\n\nDirector's feedback: {feedback}"

    def _plan_with_critic(self, task: str, bible_text: str) -> list[dict]:
        self.log("Shot Planner Agent is breaking the script into shots…")
        shots = _as_shot_list(self.agent.run_json("shot_planner", task, bible_text))
        for round_no in range(1, MAX_CRITIC_ROUNDS + 2):
            self.log(f"Critic Agent review, round {round_no}…")
            report = self.agent.run_json("critic", f"Shot list:\n{json.dumps(shots, indent=2)}", bible_text)
            report["passed"] = _passed(report)
            self.save(f"critic_round_{round_no}.json", report)
            self.critic_report = report
            if report["passed"] or round_no > MAX_CRITIC_ROUNDS:
                return shots
            self.log("Critic found issues, sending them back to the Shot Planner…")
            shots = _as_shot_list(self.agent.run_json(
                "shot_planner",
                f"{task}\n\nYour previous shot list:\n{json.dumps(shots, indent=2)}\n\n"
                f"Critic feedback to fix:\n{json.dumps(report.get('issues', []), indent=2)}",
                bible_text,
            ))
        return shots

    def prompts(self, shots: list[dict], bible: dict) -> list[dict]:
        bible_text = sb.to_text(bible)
        blocks = {n: sb.character_block(bible, n) for n in bible["characters"]}
        task = (
            f"Shot list:\n{json.dumps(shots, indent=2)}\n\n"
            f"Character blocks to copy WORD FOR WORD into every image_prompt where the character appears:\n"
            f"{json.dumps(blocks, indent=2, ensure_ascii=False)}"
        )
        self.log("Prompt Agent is writing image and video prompts…")
        prompts = self.agent.run_json("prompt_writer", task, bible_text)
        issues = sb.continuity_violations(bible, prompts, shots)
        if issues:
            self.log(f"Continuity check failed on {len(issues)} prompt(s), sending back once…")
            prompts = self.agent.run_json(
                "prompt_writer", f"{task}\n\nFix these continuity issues:\n{json.dumps(issues, indent=2)}", bible_text)
            issues = sb.continuity_violations(bible, prompts, shots)
        self.save("05_prompts.json", prompts)
        self.save("05_prompts.md", _prompts_markdown(prompts, shots, issues))
        if issues:
            self.log(f"⚠ {len(issues)} continuity issue(s) remain; they are flagged in 05_prompts.md")
        return prompts

    def run(self, idea: str) -> Path:
        self.critic_report = {}
        story = self.story(idea)
        script, bible = self.script_and_bible(story)
        shots = self.shots(script, bible)
        self.prompts(shots, bible)
        self.log(f"Done. Your shot-by-shot prompts are in {self.out / '05_prompts.md'}")
        return self.out


# ---------- pure helpers ----------
def _as_shot_list(obj) -> list[dict]:
    shots = obj.get("shots", obj) if isinstance(obj, dict) else obj
    if not isinstance(shots, list):
        raise ValueError("Shot Planner did not return a list of shots")
    return shots


def _passed(report: dict) -> bool:
    scores = report.get("scores", {})
    return all(isinstance(scores.get(c), (int, float)) and scores[c] >= PASS_SCORE for c in CRITERIA)


def _shots_preview(shots: list[dict], report: dict) -> str:
    lines = [f"{'#':<4}{'type':<18}{'camera':<16}{'sec':<5}{'emotion':<14}action"]
    for s in shots:
        lines.append(f"{str(s.get('id')):<4}{str(s.get('type'))[:17]:<18}{str(s.get('camera'))[:15]:<16}"
                     f"{str(s.get('duration_s')):<5}{str(s.get('emotion'))[:13]:<14}{s.get('action')}")
    total = sum(float(s.get("duration_s") or 0) for s in shots)
    lines.append(f"\nTotal: {len(shots)} shots, ~{total:g}s")
    if report:
        scores = " · ".join(f"{c} {report.get('scores', {}).get(c, '?')}/10" for c in CRITERIA)
        lines.append(f"Critic: {'PASS' if report.get('passed') else 'NEEDS WORK'} — {scores}")
        for i in report.get("issues", []):
            lines.append(f"  - shot {i.get('shot')}: [{i.get('criterion')}] {i.get('problem')}")
    return "\n".join(lines)


def _prompts_markdown(prompts: list[dict], shots: list[dict], issues: list[dict]) -> str:
    by_id = {s.get("id"): s for s in shots}
    out = ["# Shot prompts\n", "Generate each **image** first, approve it, then animate it with the **video** prompt.\n"]
    for p in prompts:
        s = by_id.get(p.get("shot_id"), {})
        out.append(f"## Shot {p.get('shot_id')} · {s.get('type', '')} · {s.get('duration_s', '?')}s · {s.get('emotion', '')}\n")
        out.append(f"**Image prompt**\n\n```\n{p.get('image_prompt', '')}\n```\n")
        out.append(f"**Video prompt**\n\n```\n{p.get('video_prompt', '')}\n```\n")
        if p.get("negative_prompt"):
            out.append(f"**Avoid:** {p['negative_prompt']}\n")
    if issues:
        out.append("\n## ⚠ Unresolved continuity issues\n")
        out += [f"- Shot {i['shot']}: {i['problem']}" for i in issues]
    return "\n".join(out) + "\n"


def run_dir(base: Path, idea: str) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "-", idea.lower())[:40].strip("-") or "reel"
    return base / f"{datetime.now():%Y%m%d-%H%M%S}-{slug}"
