"""Canned agent outputs so the whole pipeline can run offline (python -m studio --dry-run).

The first critic review deliberately fails on continuity, and the first prompt draft
deliberately paraphrases a character, so you can watch both quality gates do their job.
"""

from __future__ import annotations

import json
from collections import Counter

_calls: Counter = Counter()

MEERA = "late 20s, oval face, sharp jawline, small mole above left lip, long black hair in a loose side braid, faded indigo cotton kurta, silver jhumkas"
LOOK = "warm lamp light, muted blues, 35mm film grain, shallow depth of field, 9:16 vertical"

STORY = """## Logline
A young woman finally opens the letter her late grandmother left her, and finds out she was never alone.

## Heart of it
- **Who:** Meera, late 20s, back in her grandmother's hill-town house to pack it up
- **Wants:** to close the house without feeling anything
- **In the way:** an unopened letter addressed to her in her grandmother's handwriting
- **Viewer should feel:** a lump in the throat, then warmth

## Hook (first 2 seconds)
Trembling fingers on an envelope that says "For Meera, when you're ready." We need to know what's inside.

## Beats
1. Hands hesitate over the envelope on a dusty desk.
2. Meera, alone in the half-packed room, decides to open it.
3. Lamp light flickers as she unfolds the letter.
4. Her eyes fill with tears as she reads.
5. She looks up at her grandmother's empty chair by the window.
6. She smiles through the tears and unpacks one box.

## Final image
Meera placing her grandmother's shawl back on the chair, morning light coming in."""

SCRIPT = """# The Letter

INT. GRANDMOTHER'S HOUSE, STUDY — NIGHT
Fingers trace an old envelope. TEXT ON SCREEN: "For Meera, when you're ready."
Meera sits among half-packed boxes. She breathes in.
She tears the envelope open. The lamp flickers.
Her eyes move across the handwriting. They fill with tears.
She looks up at an empty rocking chair by the window.

INT. GRANDMOTHER'S HOUSE, STUDY — DAWN
Meera lifts a folded shawl out of a box and drapes it back over the chair.
Morning light spills across the room. She smiles.

Running time: about 30 seconds."""

BIBLE = {
    "characters": {
        "meera": {
            "age": "late 20s",
            "face": "oval face, sharp jawline, small mole above left lip",
            "hair": "long black hair in a loose side braid",
            "costume": "faded indigo cotton kurta, silver jhumkas",
            "movement": "deliberate, hesitant, touches her braid when anxious",
        }
    },
    "world": {"era": "present day", "location": "small hill town, old wooden house full of half-packed boxes",
              "palette": "muted blues, warm lamp light, overcast skies"},
    "style": {"camera": "mostly static, intimate close-ups", "lighting": "warm practical lamp at night, soft dawn light",
              "look": "35mm film grain, shallow depth of field, 9:16 vertical"},
}

SHOTS_V1 = [
    {"id": 1, "type": "extreme close-up", "camera": "slow push-in", "action": "fingers trace an old envelope", "duration_s": 3, "emotion": "hesitation", "characters": ["meera"]},
    {"id": 2, "type": "wide", "camera": "static", "action": "Meera sits alone among half-packed boxes", "duration_s": 3, "emotion": "loneliness", "characters": ["meera"]},
    {"id": 3, "type": "medium", "camera": "static", "action": "she tears the envelope open, lamp flickers", "duration_s": 4, "emotion": "anticipation", "characters": ["meera"]},
    {"id": 4, "type": "close-up", "camera": "static", "action": "Meera, short wavy hair falling over her face, reads the letter", "duration_s": 4, "emotion": "absorption", "characters": ["meera"]},
    {"id": 5, "type": "extreme close-up", "camera": "static", "action": "her eyes fill with tears", "duration_s": 3, "emotion": "grief", "characters": ["meera"]},
    {"id": 6, "type": "medium", "camera": "slow pan", "action": "she looks up at an empty rocking chair by the window", "duration_s": 4, "emotion": "longing", "characters": ["meera"]},
    {"id": 7, "type": "medium", "camera": "static", "action": "at dawn she drapes a folded shawl over the chair", "duration_s": 5, "emotion": "acceptance", "characters": ["meera"]},
    {"id": 8, "type": "wide", "camera": "slow push-in", "action": "morning light fills the room, she smiles", "duration_s": 4, "emotion": "warmth", "characters": ["meera"]},
]
SHOTS_V2 = [dict(s) for s in SHOTS_V1]
SHOTS_V2[3]["action"] = "Meera reads the letter, her braid over one shoulder, touching it anxiously"

CRITIC_FAIL = {
    "scores": {"hook": 8, "continuity": 4, "story": 8, "emotion": 8, "feasibility": 7},
    "issues": [{"shot": 4, "criterion": "continuity", "problem": "describes Meera with short wavy hair",
                "fix": "use the Story Bible hair exactly: long black hair in a loose side braid"}],
    "summary": "Strong hook and arc; one continuity break in shot 4.",
}
CRITIC_PASS = {
    "scores": {"hook": 8, "continuity": 9, "story": 8, "emotion": 8, "feasibility": 7},
    "issues": [],
    "summary": "Consistent, renderable, and the final shot lands the warmth.",
}


def _prompts(paraphrase_first: bool):
    out = []
    for s in SHOTS_V2:
        who = "a young woman with a braid" if (paraphrase_first and s["id"] == 2) else MEERA
        out.append({
            "shot_id": s["id"],
            "image_prompt": f"{s['type']} shot, {who}, {s['action']}, {LOOK}",
            "video_prompt": f"{s['camera']} over {s['duration_s']} seconds, {s['action']}, gentle natural motion",
            "negative_prompt": "extra fingers, distorted face, readable text, change of hairstyle or costume",
        })
    return out


def canned_output(role: str, task: str) -> str:
    _calls[role] += 1
    n = _calls[role]
    if role == "story":
        return STORY
    if role == "screenwriter":
        return SCRIPT
    if role == "bible":
        return json.dumps(BIBLE)
    if role == "shot_planner":
        return json.dumps({"shots": SHOTS_V1 if n == 1 else SHOTS_V2})
    if role == "critic":
        return json.dumps(CRITIC_FAIL if n == 1 else CRITIC_PASS)
    if role == "prompt_writer":
        return json.dumps(_prompts(paraphrase_first=(n == 1)))
    raise KeyError(role)
