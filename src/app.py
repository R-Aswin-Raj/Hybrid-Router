"""Hybrid router web server (FastAPI + uvicorn).

Serves the landing-page UI and exposes the router as an HTTP API.

Run any of these from inside ``src/``:
    python app.py                 # direct
    python -m app                 # module form
    uvicorn app:app --reload      # uvicorn CLI (auto-reload while editing)

For real routing, have BOTH backends ready:
  - Ollama running locally, AND
  - GEMINI_API_KEY set in .env
With only one available, the automatic fallback kicks in.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from router import route, classify

# ui/ lives next to src/ (one level up from this file).
UI_DIR = Path(__file__).resolve().parent.parent / "ui"

app = FastAPI(title="Hybrid LLM Router")


class ChatRequest(BaseModel):
    prompt: str
    # None / "auto" -> the router model decides; "local" or "cloud" -> forced.
    provider: str | None = None


@app.get("/health")
def health() -> dict:
    """Liveness probe."""
    return {"status": "ok"}


@app.get("/route")
def preview(prompt: str) -> dict:
    """Stage 1 only — run the router model to show the picked backend + reason
    (no answer is generated)."""
    return {"prompt": prompt, **classify(prompt)}


@app.post("/chat")
def chat(req: ChatRequest) -> dict:
    """Full flow — the router model picks a backend (or the caller forces one
    via `provider`), then that backend answers."""
    return route(req.prompt, req.provider)


# Mount the static landing page at "/". Registered last so the explicit
# /api/* routes above take precedence over the catch-all static mount.
app.mount("/", StaticFiles(directory=UI_DIR, html=True), name="ui")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
