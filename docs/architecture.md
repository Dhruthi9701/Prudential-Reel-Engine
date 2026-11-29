# Architecture — Prudential Reel Engine

## Request Flow

1. **Client (`src/ui/index.html`)** submits a marketing idea to `POST /jobs` (or `POST /generate` for synchronous callers).
2. **Middleware (`src/middleware.py`)** attaches an `X-Request-ID` header, logs request latency, and enforces sliding-window per-IP rate limiting.
3. **Validation & Brand Injection (`src/prompt/prompt_builder.py`)** checks length (5–400 chars) and word-boundary brand-safety rules, then injects Prudential PLC brand guidelines from `src/brand/brand_config.py`.
4. **Job Manager (`src/jobs/job_manager.py`)** executes video generation in a bounded `ThreadPoolExecutor` (`MAX_CONCURRENT_JOBS`) so HTTP requests return immediately with a `job_id`.
5. **Video Generator (`src/video/video_generator.py`)** routes to:
   - **Mock Mode (`src/video/mock_generator.py`)** when `MOCK_MODE=true` (MoviePy v1/v2 or bundled `Sample.mp4`),
   - **Runway ML** (`VIDEO_PROVIDER=runway`), or
   - **Google Veo** (`VIDEO_PROVIDER=veo`).
   Remote downloads stream atomically to disk with exponential backoff retries.
6. **Output Lifecycle (`src/main.py`)** serves generated `.mp4` files from `/outputs/{filename}` with path-traversal protection and prunes old files beyond `MAX_OUTPUT_FILES`.
