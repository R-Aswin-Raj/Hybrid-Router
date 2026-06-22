"""Switchable embeddings, used by the RAG projects.

IMPORTANT: an embedding vector only makes sense relative to the model that
produced it. Use the SAME embed_provider for ingestion and for querying a
given vector store, or your search results will be garbage.
"""
from openai import OpenAI
from core.config import settings


def _client() -> OpenAI:
    if settings.embed_provider == "local":
        return OpenAI(base_url=settings.ollama_base_url, api_key="ollama")
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is empty. Set EMBED_PROVIDER=local or add the key.")
    return OpenAI(base_url=settings.gemini_base_url, api_key=settings.gemini_api_key)


def embed(texts):
    """Return a list of embedding vectors for a string or list of strings."""
    if isinstance(texts, str):
        texts = [texts]
    resp = _client().embeddings.create(model=settings.embed_model, input=texts)
    return [item.embedding for item in resp.data]
