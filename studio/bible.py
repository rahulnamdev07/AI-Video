"""The Story Bible: one shared source of truth every agent reads from."""

from __future__ import annotations

import json

REQUIRED_CHARACTER_FIELDS = ("age", "face", "hair", "costume", "movement")


def validate(bible: dict) -> list[str]:
    """Return a list of problems; empty means the bible is usable."""
    problems = []
    chars = bible.get("characters")
    if not isinstance(chars, dict) or not chars:
        problems.append("bible has no characters")
        chars = {}
    for name, c in chars.items():
        for field in REQUIRED_CHARACTER_FIELDS:
            if not str(c.get(field, "")).strip():
                problems.append(f"character '{name}' is missing '{field}'")
    for section in ("world", "style"):
        if not isinstance(bible.get(section), dict):
            problems.append(f"bible is missing the '{section}' section")
    return problems


def character_block(bible: dict, name: str) -> str:
    """The exact description every prompt must contain, word for word."""
    c = bible["characters"][name]
    return ", ".join(str(c[f]) for f in ("age", "face", "hair", "costume"))


def to_text(bible: dict) -> str:
    return json.dumps(bible, indent=2, ensure_ascii=False)


def continuity_violations(bible: dict, prompts: list[dict], shots: list[dict]) -> list[dict]:
    """Deterministic check: does every prompt copy each character block verbatim?

    This is the 'word for word' rule enforced in code, not left to the model.
    """
    by_id = {s["id"]: s for s in shots}
    issues = []
    for p in prompts:
        shot = by_id.get(p.get("shot_id"), {})
        for name in shot.get("characters", []):
            if name not in bible.get("characters", {}):
                issues.append({"shot": p.get("shot_id"), "problem": f"unknown character '{name}'"})
                continue
            block = character_block(bible, name)
            if block not in p.get("image_prompt", ""):
                issues.append({
                    "shot": p.get("shot_id"),
                    "problem": f"image_prompt does not contain {name}'s Story Bible description verbatim",
                    "fix": f"include exactly: {block}",
                })
    return issues
