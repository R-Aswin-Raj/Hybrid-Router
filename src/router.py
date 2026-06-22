"""Two-stage routing.

Stage 1 — ``classify()``: a small, fast "router" model reads the prompt and
decides whether it should be answered LOCALLY (cheap, private) or in the CLOUD
(more capable, more up to date). If the router model can't be reached, we fall
back to a quick keyword heuristic so routing never hard-fails.

Stage 2 — ``route()``: the chosen backend answers the prompt, with automatic
failover to the other backend if the first one errors out.
"""
import json
import re

from openai import OpenAI

from core.config import settings

# Fallback heuristic — only used when the router model is unavailable.
COMPLEX_HINTS = (
    "analyze", "compare", "in detail", "step by step",
    "reason", "prove", "evaluate", "explain why",
)

ROUTER_SYSTEM = (
    "You are a fast routing classifier for a hybrid LLM system. "
    "You do NOT answer the user's question — you only decide which backend should answer it.\n\n"
    "Backends:\n"
    "- LOCAL: a small, offline model. Free and private, but limited knowledge that may be "
    "out of date. Best for simple, short, casual, or static general-knowledge prompts.\n"
    "- CLOUD: a large, up-to-date model. Choose it when the prompt needs any of:\n"
    "  * recent / current / real-time info (today's news, prices, latest releases — anything "
    "time-sensitive or likely after a small model's training cutoff)\n"
    "  * deep reasoning, multi-step analysis, comparisons, or trade-off evaluation\n"
    "  * a long, detailed, or high-stakes answer where quality really matters\n"
    "  * niche or expert domains a small model would likely get wrong\n\n"
    "Otherwise choose LOCAL.\n\n"
    "Reply with ONLY a compact JSON object and nothing else:\n"
    '{"target": "local" or "cloud", "reason": "<max 12 words>"}'
)


def _client_and_model(provider: str):
    if provider == "local":
        return OpenAI(base_url=settings.ollama_base_url, api_key="ollama"), settings.local_model
    return OpenAI(base_url=settings.gemini_base_url, api_key=settings.gemini_api_key), settings.gemini_model


def _router_client_and_model():
    if settings.router_provider == "local":
        return OpenAI(base_url=settings.ollama_base_url, api_key="ollama"), settings.router_model
    return OpenAI(base_url=settings.gemini_base_url, api_key=settings.gemini_api_key), settings.router_model


def heuristic_provider(prompt: str) -> str:
    """Fast keyword/length fallback. Returns 'local' or 'gemini'."""
    is_long = len(prompt.split()) > 120
    is_complex = any(h in prompt.lower() for h in COMPLEX_HINTS)
    return "gemini" if (is_long or is_complex) else "local"


def _parse_decision(raw: str) -> tuple[str, str]:
    """Extract (target, reason) from the router model's reply."""
    # Qwen3 may wrap reasoning in <think>...</think>; drop it before parsing.
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            target = str(data.get("target", "")).strip().lower()
            if target in ("local", "cloud"):
                return target, str(data.get("reason", "")).strip()
        except json.JSONDecodeError:
            pass
    # Last resort: scan the model's own words for a verdict.
    low = text.lower()
    if "cloud" in low and "local" not in low:
        return "cloud", "parsed from text"
    if "local" in low and "cloud" not in low:
        return "local", "parsed from text"
    raise ValueError(f"unparseable router reply: {raw!r}")


def classify(prompt: str) -> dict:
    """Stage 1 — the small router model decides local vs cloud.

    Returns {provider, reason, via, router_model}. ``provider`` is 'local' or
    'gemini'; ``via`` is 'llm' (router model decided) or 'heuristic' (fallback).
    """
    try:
        client, model = _router_client_and_model()
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": ROUTER_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            # Ollama routes a thinking model's <think> block to a separate
            # `reasoning` field, leaving clean JSON in `content`. Those reasoning
            # tokens still count against this budget, so keep it generous enough
            # that the JSON verdict is never truncated. A big thinking model like
            # qwen3:4b can ramble ~1k+ reasoning tokens; a tiny NON-thinking router
            # (qwen2.5:1.5b, llama3.2:1b) answers instantly and barely uses any.
            max_tokens=2048,
        )
        target, reason = _parse_decision(resp.choices[0].message.content or "")
        return {
            "provider": "gemini" if target == "cloud" else "local",
            "reason": reason,
            "via": "llm",
            "router_model": model,
        }
    except Exception as e:
        return {
            "provider": heuristic_provider(prompt),
            "reason": f"router unavailable ({type(e).__name__}); used keyword heuristic",
            "via": "heuristic",
            "router_model": None,
        }


def _normalize_provider(provider: str | None) -> str | None:
    """Map a caller's backend choice to an internal id, or None for auto-route."""
    if not provider:
        return None
    p = provider.strip().lower()
    if p in ("local", "ollama"):
        return "local"
    if p in ("cloud", "gemini"):
        return "gemini"
    return None  # "auto" or anything unknown -> let the router decide


def route(prompt: str, provider: str | None = None) -> dict:
    """Stage 2 — pick a backend, then answer with failover to the other.

    If ``provider`` is 'local'/'cloud' the router model is skipped and that
    backend is used (auto routing off). Otherwise ``classify()`` decides.
    """
    forced = _normalize_provider(provider)
    if forced:
        decision = {
            "provider": forced,
            "reason": "user-selected backend (auto routing off)",
            "via": "manual",
            "router_model": None,
        }
    else:
        decision = classify(prompt)

    primary = decision["provider"]
    fallback = "local" if primary == "gemini" else "gemini"
    for backend in (primary, fallback):
        try:
            client, model = _client_and_model(backend)
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                # Local Qwen3 is a thinking model: its <think> tokens count
                # against this budget, so a small ceiling can truncate the real
                # answer to empty. Give it room to think *and* answer.
                max_tokens=2048,
            )
            return {
                "decision": decision,
                "provider": backend,
                "model": model,
                "answer": resp.choices[0].message.content,
            }
        except Exception as e:
            print(f"[router] {backend} failed ({type(e).__name__}) — trying fallback...")
    return {"decision": decision, "provider": None, "model": None, "answer": "All backends failed."}
