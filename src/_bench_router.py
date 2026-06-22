"""Temporary benchmark: pick the best small router model. Safe to delete.

Scores each candidate on a labeled routing set:
  - acc    : correct decisions / total (an unusable/truncated reply counts wrong)
  - usable : replies that parsed into a valid local/cloud verdict
  - avg/med: per-call latency in seconds (model warmup excluded)
"""
import statistics
import time
import warnings

warnings.filterwarnings("ignore")

from openai import OpenAI
from core.config import settings
from router import ROUTER_SYSTEM, _parse_decision

client = OpenAI(base_url=settings.ollama_base_url, api_key="ollama")

MODELS = [
    "qwen3:0.6b",
    "qwen3:1.7b",
    "qwen3:4b",      # current default (thinking) — baseline
    "llama3.2:1b",
    "qwen2.5:1.5b",
    "gemma3:1b",
]

# (prompt, expected target). Balanced: static/simple -> local, recent/complex -> cloud.
TESTS = [
    ("Hi, how are you?", "local"),
    ("What is the capital of France?", "local"),
    ("What is 7 times 8?", "local"),
    ("Define photosynthesis in one sentence.", "local"),
    ("Translate 'good morning' to Spanish.", "local"),
    ("What color is a banana?", "local"),
    ("What are the latest AI model releases this week?", "cloud"),
    ("Who won the game last night?", "cloud"),
    ("What's the current price of Bitcoin right now?", "cloud"),
    ("Give me today's top news headlines.", "cloud"),
    ("Compare RAG vs fine-tuning with detailed trade-offs and recommend one.", "cloud"),
    ("Analyze step by step the geopolitical impact of recent oil price changes.", "cloud"),
    ("Evaluate in detail the pros and cons of microservices vs monolith for a large enterprise.", "cloud"),
]


def decide(model, prompt):
    t0 = time.perf_counter()
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": ROUTER_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            max_tokens=2048,
        )
        raw = resp.choices[0].message.content or ""
    except Exception as e:
        return None, time.perf_counter() - t0, f"ERR:{type(e).__name__}"
    dt = time.perf_counter() - t0
    try:
        target, _ = _parse_decision(raw)
        return target, dt, "ok"
    except Exception:
        return None, dt, "unparsed"


print(f"{'model':<15}{'acc':>6}{'usable':>8}{'avg_s':>8}{'med_s':>8}")
results = []
for m in MODELS:
    warm, _, status = decide(m, "warmup hello")
    if status.startswith("ERR"):
        print(f"{m:<15}  SKIP ({status})")
        continue
    correct = usable = 0
    lat, detail = [], []
    for prompt, exp in TESTS:
        target, dt, st = decide(m, prompt)
        lat.append(dt)
        if target is not None:
            usable += 1
            correct += (target == exp)
        detail.append((exp, target))
    n = len(TESTS)
    acc, use = correct / n, usable / n
    avg, med = statistics.mean(lat), statistics.median(lat)
    results.append((m, acc, use, avg, med, detail))
    print(f"{m:<15}{acc:>6.0%}{use:>8.0%}{avg:>8.2f}{med:>8.2f}")

print("\nper-prompt:  . = correct   X = wrong   _ = unusable(truncated/no JSON)")
labels = "".join("L" if exp == "local" else "C" for _, exp in TESTS)
print(f"{'expected (L/C)':<15} {labels}")
for m, acc, use, avg, med, detail in results:
    line = "".join("." if t == e else ("_" if t is None else "X") for e, t in detail)
    print(f"{m:<15} {line}")
