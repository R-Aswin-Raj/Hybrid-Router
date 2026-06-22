"""Central configuration. Reads .env and decides which backend to use.

The whole point of this file: change ONE value (LLM_PROVIDER) and every
project switches between your local model and the cloud model.
"""
import os
from dotenv import load_dotenv

load_dotenv()  # loads variables from a .env file in the project root


class Settings:
    # Which backend powers chat: "local" (Ollama / Qwen3) or "gemini" (Google free API)
    provider = os.getenv("LLM_PROVIDER", "local").lower()

    # Embeddings can use a different backend than chat. Defaults to the same one.
    # Tip: keeping this on "local" (Ollama) is free, fast, and avoids cloud quotas.
    embed_provider = os.getenv("EMBED_PROVIDER", provider).lower()

    # ---- Local (Ollama) model names ----
    local_model = os.getenv("LOCAL_MODEL", "qwen3:8b")
    local_embed_model = os.getenv("LOCAL_EMBED_MODEL", "nomic-embed-text")
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")

    # ---- Cloud (Google Gemini) model names ----
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    gemini_embed_model = os.getenv("GEMINI_EMBED_MODEL", "text-embedding-004")
    gemini_api_key = os.getenv("GEMINI_API_KEY", "")
    gemini_base_url = os.getenv(
        "GEMINI_BASE_URL",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
    )

    # ---- Router (the small, fast model that decides local vs cloud) ----
    # Runs on "local" (Ollama) by default so routing stays free and private.
    # qwen3:1.7b won a benchmark of small models for this task — best accuracy
    # and it always returns a usable verdict (see README). If it isn't pulled,
    # router.py falls back to the keyword heuristic automatically.
    router_provider = os.getenv("ROUTER_PROVIDER", "local").lower()
    router_model = os.getenv("ROUTER_MODEL", "qwen3:1.7b")

    @property
    def chat_model(self) -> str:
        return self.local_model if self.provider == "local" else self.gemini_model

    @property
    def embed_model(self) -> str:
        return self.local_embed_model if self.embed_provider == "local" else self.gemini_embed_model


settings = Settings()
