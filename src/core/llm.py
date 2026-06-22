"""Switchable chat client: one interface, two backends.

Both Ollama and Gemini speak the OpenAI API format, so we use the single
`openai` library and just point it at a different URL + key + model.
Switch backends by editing LLM_PROVIDER in your .env file. No code changes.
"""
import re
from openai import OpenAI
from core.config import settings


def _client() -> OpenAI:
    if settings.provider == "local":
        # Ollama ignores the api_key but the library requires a non-empty string.
        return OpenAI(base_url=settings.ollama_base_url, api_key="ollama")
    if settings.provider == "gemini":
        if not settings.gemini_api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is empty. Add it to .env, or set LLM_PROVIDER=local."
            )
        return OpenAI(base_url=settings.gemini_base_url, api_key=settings.gemini_api_key)
    raise ValueError(f"Unknown LLM_PROVIDER={settings.provider!r}. Use 'local' or 'gemini'.")


def _strip_thinking(text: str) -> str:
    # Qwen3 can emit <think>...</think> reasoning blocks; remove them for clean output.
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def chat(messages, temperature: float = 0.2, max_tokens: int = 1024, **kwargs) -> str:
    """Send a list of chat messages, return the assistant's text reply."""
    resp = _client().chat.completions.create(
        model=settings.chat_model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        **kwargs,
    )
    return _strip_thinking(resp.choices[0].message.content or "")


def ask(prompt: str, system: str | None = None, **kwargs) -> str:
    """Convenience helper for a single-turn question."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return chat(messages, **kwargs)


if __name__ == "__main__":
    # Smoke test:  python -m core.llm
    print(f"Provider: {settings.provider} | Model: {settings.chat_model}")
    print(ask("Reply with one short friendly sentence."))
