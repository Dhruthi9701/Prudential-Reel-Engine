# Prudential Reel Engine 🎬

> AI-powered branded short-video generator for Prudential PLC.
> Type a marketing idea → get a Prudential-branded vertical reel.

---

## What it does

The Reel Engine takes a plain English marketing idea and turns it into a short-form video (Instagram Reel / YouTube Shorts style) that automatically complies with Prudential PLC's brand guidelines — colors, tone, visual style, and format.

**User types:** `"a family protecting their future"`
**System returns:** A 9:16 portrait video featuring real people, Prudential red accents, warm lighting, and an optimistic tone — ready to post.

---

## How branding is enforced

Brand enforcement is done in code, not in a manual checklist:

1. **`src/brand/brand_config.py`** — single source of truth for all Prudential brand guidelines (colors, tone, visual style, what to avoid)
2. **`src/prompt/prompt_builder.py`** — automatically injects brand guidelines into every user idea before sending to the AI
3. **Result:** Users never need to know anything about brand guidelines — the system handles it

The user idea and the brand context are separated. Changing brand guidelines means editing one file; the rest of the system updates automatically.

---

## Architecture

```
User input (text idea)
        ↓
validate_idea()           ← input validation + brand-safety check
        ↓
build_video_prompt()      ← injects Prudential brand context
        ↓
Google Veo (Gemini API)   ← generates the video
        ↓
.mp4 saved to /outputs/
        ↓
FastAPI serves it back    ← user sees + downloads the video
```

---

## Quick start

```bash
# 1. Clone and install
git clone https://github.com/your-username/Prudential-Reel-Engine.git
cd Prudential-Reel-Engine
pip install -r requirements.txt

# 2. Add your Gemini API key
cp config/.env.example config/.env
# Edit config/.env and set GEMINI_API_KEY=your_key_here

# 3. Start the server
python scripts/run.py

# 4. Open in browser
# http://localhost:8000
```

Get a free Gemini API key at: https://aistudio.google.com/apikey

---

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Frontend UI |
| `GET` | `/health` | Health check + API key & mock mode status |
| `GET` | `/brand` | Full Prudential brand config as JSON |
| `GET` | `/preview?idea=...` | Preview branded prompt (no API call) |
| `POST` | `/jobs` | Enqueue an async video generation job (`202`) |
| `GET` | `/jobs/{job_id}` | Poll async job status & `video_url` |
| `POST` | `/generate` | Synchronous video generation endpoint |
| `GET` | `/api/docs` | Interactive Swagger docs |

**Docker:**
```bash
docker build -t prudential-reel-engine .
docker run -p 8000:8000 --env-file config/.env prudential-reel-engine
```

**Generate example:**
```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"idea": "a family securing their future"}'
```

---

## Project structure

```
Prudential-Reel-Engine/
├── src/
│   ├── brand/
│   │   └── brand_config.py       ← Prudential brand guidelines (colors, tone, style)
│   ├── prompt/
│   │   └── prompt_builder.py     ← brand injection layer
│   ├── video/
│   │   └── video_generator.py    ← Google Veo via Gemini API
│   ├── ui/
│   │   └── index.html            ← frontend UI
│   └── main.py                   ← FastAPI backend
├── config/
│   ├── settings.py               ← environment settings
│   └── .env.example              ← API key template
├── tests/
│   └── test_prompt_builder.py    ← unit tests
├── docs/
│   ├── architecture.md           ← detailed architecture notes
│   └── branch-strategy.md        ← Git branch & PR strategy
├── scripts/
│   └── run.py                    ← server startup
├── outputs/                      ← generated videos (gitignored)
├── requirements.txt
└── .gitignore
```

---

## Running tests

```bash
pytest tests/ -v
```

All tests run without an API key — they test the brand injection and validation logic only.

---

## Tech stack

| Layer | Technology |
|-------|-----------|
| Video generation | Google Veo 2.0 via Gemini API |
| Backend | FastAPI + Uvicorn |
| Brand config | Pure Python (no framework) |
| Frontend | Vanilla HTML/CSS/JS |
| Tests | pytest |

---

## Built for Prudential Hackathon — Group C
