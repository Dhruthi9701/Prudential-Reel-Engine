# 🎬 Prudential Reel Engine

> AI-powered branded short-video generator — aligned with Prudential PLC's brand guidelines.

---

## What It Does

The **Prudential Reel Engine** takes a marketing idea as plain-text input and generates a branded short video (Instagram Reel / YouTube Shorts format) that reflects Prudential's visual identity, tone, and values.

**Input:** `"Show a family securing their future with Prudential"`  
**Output:** A 15–30 second branded video reel

---

## Prudential Brand Guidelines (from prudentialplc.com)

| Element | Spec |
|---|---|
| **Primary Color** | Deep Red `#ED1C24` |
| **Secondary Color** | White `#FFFFFF` |
| **Dark Accent** | Near-black `#1A1A1A` |
| **Support Color** | Warm Light Gray `#F5F5F5` |
| **Tone** | Trusted, warm, human, empowering |
| **Mission** | *"For every life, we are partners. For every future, we are protectors."* |
| **Audience** | Asia & Africa — families, individuals, young professionals |
| **Visual Style** | Clean, aspirational, human-centric, diverse faces |
| **Logo Usage** | Prudential red + white wordmark, bottom-right or top-left corner |
| **Font Style** | Clean sans-serif, confident weight |

---

## Architecture

```
prudential-reel-engine/
├── src/
│   ├── brand/          # Brand config, color palette, prompt templates
│   ├── prompt/         # Prompt builder — injects brand context into user idea
│   ├── video/          # Video generation API integration (RunwayML / Kling)
│   └── ui/             # Frontend — simple web interface for input/output
├── config/             # API keys, environment config
├── tests/              # Unit + integration tests
├── scripts/            # Dev utilities (setup, run, lint)
├── docs/               # Architecture diagrams, decisions, API notes
└── README.md
```

---

## Tech Stack

| Layer | Tool |
|---|---|
| Video Generation | RunwayML Gen-3 / Kling API |
| Prompt Engineering | Python + brand config injection |
| Backend | Python (FastAPI) |
| Frontend | HTML + Vanilla JS (minimal, fast) |
| Config | `.env` + `config/settings.py` |

---

## Quickstart

```bash
# 1. Clone and setup
git clone <your-repo-url>
cd prudential-reel-engine
pip install -r requirements.txt

# 2. Set up env vars
cp config/.env.example config/.env
# Add your RUNWAY_API_KEY or KLING_API_KEY

# 3. Run the app
python scripts/run.py
# Visit http://localhost:8000
```

---

## Commit Strategy

Every stage is committed separately:
- `feat: initial project structure`
- `feat: brand config and prompt builder`
- `feat: video generation module`
- `feat: FastAPI backend`
- `feat: frontend UI`
- `test: add unit tests`
- `docs: update README`

Main branch is **protected** — all changes via PRs.

---

## What Makes This Unique vs Other Groups

- Brand context is **auto-injected** — user doesn't need to think about guidelines
- Prompt builder pulls live brand config, not hardcoded strings
- Visual style enforcer ensures Prudential red, clean backgrounds, human faces
- Modular design: swap video API without changing the rest

---

*Built for Prudential PLC Hackathon 2026 — Group C*
