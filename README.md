# 🎬 AI Video Studio

**A multi-agent AI film studio built with Claude.** Turn a one-line idea into a story, a script, a Story Bible, a critic-reviewed shot list and ready-to-paste image and video prompts for your next AI reel, with you as the director at every step.

![AI Video Studio](docs/images/01-cover.png)

> Companion code for the *Within the World of AI* newsletter: **"You've Watched Hundreds of AI Reels. Ever Thought of Making One?"**

---

## Why this exists

Most AI reels fall flat for the same three reasons: the character's **face changes** every shot, the visuals are pretty but **there's no story**, and it feels like **random clips stitched together**.

None of those are video-model problems. They're **orchestration** problems. A real film has a crew: a writer, a cinematographer, a script supervisor, a test audience and a director. This project gives each of those jobs to its own Claude agent, gives them one shared source of truth, and keeps a human in charge.

![Filmmaking already is a multi-agent system](docs/images/03-crew-to-agents.png)

## How it works

![Architecture](docs/images/04-architecture.png)

| Stage | Agent | Output |
|---|---|---|
| 1 | **Story Agent** | Logline, who/wants/obstacle/feeling, the 2-second hook, beats. Pushes back on weak ideas. |
| 2 | **Screenwriter Agent** | A tight, mostly visual script written for mute viewing |
| — | **Story Bible** | Characters, world and style as JSON: the single source of truth |
| 3 | **Shot Planner Agent** | 8–10 shots for a 30s reel: framing, camera, action, duration, emotion |
| 4 | **Critic Agent** | Scores hook, continuity, story, emotion and feasibility, and sends failures back automatically |
| 5 | **Prompt Agent** | An image prompt (key frame) and a video prompt (motion) for every shot |
| 👤 | **You** | Approve, redirect or quit at three gates: Story → Story Bible → Shots |

**Claude is the brain of the studio, not the camera.** It handles story, continuity and prompts. You render the visuals with whichever image and video tools you prefer, so you can swap tools without touching the pipeline.

### The Story Bible: the fix for character drift

![Story Bible](docs/images/05-story-bible.png)

Character drift is a **context problem**. If every prompt describes your hero slightly differently, every clip shows a slightly different hero. So every character's look lives in one place, and the rule is that **prompts copy it word for word**.

That rule isn't left to the model. [`studio/bible.py`](studio/bible.py) checks every image prompt in code and sends back any that paraphrase a character.

### The Critic: catch it in text, before you pay to render it

![Critic](docs/images/07-critic.png)

Every shot list is scored on five criteria before it reaches you. Any score below **7/10** goes back to the Shot Planner with specific fixes, for up to 2 automatic rounds. A broken shot caught in text costs nothing; the same shot caught after rendering costs credits and time.

### You are the director

![Human director](docs/images/08-human-director.png)

At each gate you can **approve**, **redirect** (type what should change and that agent tries again) or **quit**. Nothing moves forward without your yes.

---

## Quick start

Requires Python 3.10+ and a [Claude API key](https://platform.claude.com/).

**Windows (PowerShell)**
```powershell
git clone https://github.com/rahulnamdev07/AI-Video.git
cd AI-Video
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:ANTHROPIC_API_KEY = "your-key-here"
```

**macOS / Linux**
```bash
git clone https://github.com/rahulnamdev07/AI-Video.git
cd AI-Video
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key-here"
```

### Try it offline first (no API key, no cost)

```bash
python -m studio "a woman opens a letter from her late grandmother" --dry-run
```

Dry-run mode plays the whole pipeline with canned outputs. You'll see the Critic fail the first shot list on continuity and send it back, and the code-level continuity check catch a paraphrased character in the prompts. Both quality gates in action.

### Make your first reel

```bash
python -m studio "a street-food vendor's last night before the stall is demolished"
```

or from a file, with a different length:

```bash
python -m studio --idea-file examples/idea.txt --seconds 45
```

| Option | What it does |
|---|---|
| `--seconds N` | Target reel length (default 30) |
| `--out DIR` | Where to save runs (default `./runs`) |
| `--dry-run` | Offline demo with canned outputs, no API calls |
| `--auto-approve` | Skip the human gates (not recommended: you're the director) |

## What you get

Each run creates a folder in `runs/`:

```
runs/20261205-223121-a-street-food-vendor/
├── 01_story.md           # approved story
├── 02_script.md          # script
├── 03_story_bible.json   # approved Story Bible
├── 04_shots.json         # approved shot list
├── critic_round_N.json   # every critic review, with scores and issues
├── 05_prompts.json       # prompts, machine-readable
└── 05_prompts.md         # 👈 open this: copy-paste prompts, shot by shot
```

**Then render it:** for each shot in `05_prompts.md`, generate the **image prompt** as a still in your image tool, approve it, then animate that still with the **video prompt** in your video tool. Starting from an approved still gives you far more control than going straight from text to video. Cut the clips together in order and add sound.

## Customize

- **Agent behaviour:** every agent's instructions are plain Markdown in [`prompts/`](prompts/). Edit them freely.
- **Quality bar:** `PASS_SCORE` and `MAX_CRITIC_ROUNDS` at the top of [`studio/pipeline.py`](studio/pipeline.py).
- **Model and effort:** set `AI_VIDEO_MODEL` (default `claude-opus-5-5`) and `AI_VIDEO_EFFORT` (`low` · `medium` · `high` · `xhigh` · `max`, default `high`).

## Project structure

```
AI-Video/
├── prompts/            # one Markdown system prompt per agent
│   ├── story.md
│   ├── screenwriter.md
│   ├── bible.md
│   ├── shot_planner.md
│   ├── critic.md
│   └── prompt_writer.md
├── studio/
│   ├── __main__.py     # CLI
│   ├── pipeline.py     # orchestration, critic loop, human gates
│   ├── bible.py        # Story Bible validation + word-for-word continuity check
│   ├── llm.py          # Claude API wrapper
│   └── dry_run.py      # canned outputs for the offline demo
├── examples/           # sample idea and Story Bible
└── docs/images/        # diagrams
```

## Notes

- **Cost:** a run makes 6–11 Claude calls (more if you redirect or the Critic sends work back). Use `--dry-run` to explore for free, and lower `AI_VIDEO_EFFORT` for quick drafts.
- **Refusals:** requests use server-side fallbacks, so if a request is declined the API retries it on a fallback model. If it's still declined, the run stops with a clear message.
- **Originality:** the agents are told to invent original characters and stories, never real people or characters from existing films. Please keep it that way when you edit the prompts, and label your reels as AI-generated.

## Related

- 📊 [Your AI Agent Sounds Confident. But Can You Trust Its Decisions?](https://medium.com/@rahulnamdevcs75/your-ai-agent-sounds-confident-but-can-you-trust-its-decisions-d3c07c381e82): why evaluating the process, not just the final answer, matters. That idea is behind the Critic Agent.

## License

[MIT](LICENSE)
