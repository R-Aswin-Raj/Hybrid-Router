<p align="center">
  <img src="assets/hero-section.png" alt="Hybrid LLM Router — Landing Page" width="100%" />
</p>

<h1 align="center">⚡ Hybrid LLM Router</h1>

<p align="center">
  <strong>Intelligent two-stage routing engine that sends every prompt to the right LLM backend — automatically.</strong><br/>
  Simple queries stay <em>local &amp; free</em>, complex ones go to the <em>cloud</em>. Automatic failover keeps you online.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-blue?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Ollama-local_LLM-black?logo=ollama" alt="Ollama" />
  <img src="https://img.shields.io/badge/Gemini_Flash-free_tier-4285F4?logo=google&logoColor=white" alt="Gemini" />
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License" />
</p>

---

## 🎯 The Problem

Running every prompt through a powerful cloud API is **expensive and unnecessary**. A question like *"What is the capital of France?"* doesn't need Gemini — your local model handles it just fine. But a request like *"Compare RAG vs fine-tuning step by step"* genuinely benefits from a larger, more capable model.

**Hybrid Router solves this** by using a tiny, fast router model to classify each prompt before it's answered, then routing it to the best backend — with automatic failover if anything goes down.

---

## 🔀 How Routing Works

<p align="center">
  <img src="assets/routing-flow.png" alt="Routing Flow Diagram" width="650" />
</p>

The router uses a **two-stage architecture**:

### Stage 1 — Classification (`classify()`)

A small, fast **router model** (`qwen3:1.7b` by default) reads each prompt and decides:

| Decision  | When                                                                 | Backend                    |
|-----------|----------------------------------------------------------------------|----------------------------|
| **LOCAL** | Simple, casual, static general knowledge                             | Ollama · Qwen3 8B (free)   |
| **CLOUD** | Complex reasoning, current events, multi-step analysis, niche topics | Gemini Flash (free tier)    |

The router model returns a JSON verdict with a reason:
```json
{"target": "cloud", "reason": "needs deep multi-step analysis"}
```

If the router model is unavailable, a **keyword heuristic fallback** kicks in instantly (prompt length > 120 words or complexity keywords like *"analyze"*, *"step by step"*, *"evaluate"*).

### Stage 2 — Answer with Failover (`route()`)

The chosen backend answers the prompt. If it fails, the router **automatically retries with the other backend** — zero downtime, zero manual intervention.

---

## 💻 Demo

<p align="center">
  <img src="assets/terminal-demo.png" alt="Terminal Demo — Router in Action" width="650" />
</p>

The router classifies each prompt and shows which backend answered:

- **Simple question** → routed to `local` → answered by Ollama (Qwen3 8B) — free & instant
- **Complex analysis** → routed to `cloud` → answered by Gemini Flash — powerful & up-to-date

---

## 🌐 Landing Page & Live Playground

The project includes a **full interactive landing page** with a live playground where you can test the router in your browser.

<p align="center">
  <img src="assets/landing-page-tour.webp" alt="Landing Page Tour" width="100%" />
</p>

<details>
<summary><strong>📸 More Screenshots</strong></summary>

### Features Grid
<p align="center">
  <img src="assets/features-grid.png" alt="Features Grid" width="100%" />
</p>

### How It Works Flow
<p align="center">
  <img src="assets/how-it-works.png" alt="How It Works" width="100%" />
</p>

### Architecture View
<p align="center">
  <img src="assets/architecture.png" alt="Architecture" width="100%" />
</p>

### Tech Stack
<p align="center">
  <img src="assets/tech-stack.png" alt="Tech Stack" width="100%" />
</p>

</details>

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Ollama** installed and running ([download](https://ollama.com))
- *(Optional)* A free **Gemini API key** from [AI Studio](https://aistudio.google.com/apikey) — no credit card needed

### 1. Clone & Install

```bash
git clone https://github.com/your-username/hybrid-router.git
cd hybrid-router

python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
cp .env.example .env
```

### 2. Pull the Models

```bash
# Router model (tiny, ~1GB — used for classification only)
ollama pull qwen3:1.7b

# Main local model (used for answering simple prompts)
ollama pull qwen3:8b
```

### 3. Configure

Edit `.env` to add your Gemini API key (optional — without it, cloud requests will failover to local):

```env
LLM_PROVIDER=local
GEMINI_API_KEY=your_key_here     # Free key from aistudio.google.com/apikey

ROUTER_PROVIDER=local
ROUTER_MODEL=qwen3:1.7b
```

### 4. Run

```bash
cd src
python app.py
```

Open **http://localhost:8000** in your browser to see the landing page and try the live playground.

> **Note:** With only one backend available, the automatic failover handles it gracefully. You don't need both to get started.

---

## 🏗️ Project Structure

```
hybrid-router/
├── src/                        ← Backend source code
│   ├── core/                   ← Shared LLM & config layer
│   │   ├── __init__.py
│   │   ├── config.py           ← Centralized .env-driven settings
│   │   ├── llm.py              ← Switchable chat client (OpenAI-compat)
│   │   └── embeddings.py       ← Vector embedding generation
│   ├── router.py               ← Two-stage routing: classify() → route()
│   └── app.py                  ← FastAPI server + static file mount
│
├── ui/                         ← Frontend landing page
│   ├── index.html              ← Landing page with live playground
│   ├── styles.css              ← Dark theme, glassmorphism, animations
│   └── script.js               ← Typing demo, scroll reveals, playground
│
├── assets/                     ← README images & recordings
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🔌 API Reference

The FastAPI server exposes three endpoints:

### `GET /health`
Liveness probe.
```json
{"status": "ok"}
```

### `GET /route?prompt=...`
**Stage 1 only** — runs the router model to show the picked backend and reason (no answer generated).
```bash
curl "http://localhost:8000/route?prompt=What+is+the+capital+of+France"
```
```json
{
  "prompt": "What is the capital of France?",
  "provider": "local",
  "reason": "simple general knowledge question",
  "via": "llm",
  "router_model": "qwen3:1.7b"
}
```

### `POST /chat`
**Full flow** — the router picks a backend (or you force one), then that backend answers.
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Compare RAG vs fine-tuning step by step", "provider": null}'
```
```json
{
  "decision": {
    "provider": "gemini",
    "reason": "needs deep multi-step analysis",
    "via": "llm",
    "router_model": "qwen3:1.7b"
  },
  "provider": "gemini",
  "model": "gemini-2.5-flash",
  "answer": "Let me break down the key differences between RAG and fine-tuning..."
}
```

Set `"provider": "local"` or `"provider": "cloud"` to force a specific backend (auto-routing off).

---

## ⚙️ Configuration

All settings are controlled via environment variables in `.env`:

| Variable          | Default                      | Description                                      |
|-------------------|------------------------------|--------------------------------------------------|
| `LLM_PROVIDER`    | `local`                      | Default chat backend: `local` or `gemini`         |
| `LOCAL_MODEL`     | `qwen3:8b`                   | Ollama model for answering prompts                |
| `GEMINI_MODEL`    | `gemini-2.5-flash`           | Google cloud model for complex prompts            |
| `GEMINI_API_KEY`  | *(empty)*                    | Free key from [AI Studio](https://aistudio.google.com/apikey) |
| `ROUTER_PROVIDER` | `local`                      | Where the router model runs                       |
| `ROUTER_MODEL`    | `qwen3:1.7b`                 | Small fast model for prompt classification        |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1`  | Ollama API endpoint                               |
| `EMBED_PROVIDER`  | same as `LLM_PROVIDER`      | Backend for embeddings                            |

---

## ✨ Features

| Feature                | Description                                                                                             |
|------------------------|---------------------------------------------------------------------------------------------------------|
| 🧠 **Smart LLM Routing** | A tiny router model classifies each prompt by complexity, recency needs, and depth                     |
| 🔄 **Auto Failover**     | If the chosen backend is down, seamlessly retries with the other — zero downtime                       |
| 🛡️ **Privacy First**     | Simple prompts never leave your machine; only complex queries go to the cloud                          |
| 💰 **Cost Optimization** | ~90% of traffic stays on your free local model; cloud credits reserved for what needs them             |
| 🔧 **Zero Config Switch**| Change one env variable to flip backends — no code changes, no redeployment                            |
| 🔌 **Unified API**       | Both backends speak OpenAI-compatible format — one library, two providers, completely transparent      |
| 🌐 **Interactive UI**    | Landing page with live playground — test the router in your browser                                    |
| 🚀 **FastAPI Server**    | Production-ready HTTP API with health checks and static file serving                                   |

---

## 🗺️ Roadmap

- [ ] **Smarter routing** — replace the keyword heuristic with a lightweight classifier (or a cheap LLM call) that predicts task difficulty before routing
- [ ] **Cost dashboard** — log which backend served each request and estimate monthly spend
- [ ] **Response caching** — never send the same prompt to a model twice
- [ ] **Unified OpenAI-compatible endpoint** — wrap the router as a single API so any app can point at it transparently
- [ ] **Latency-aware fallback** — switch to cloud if the local model is slow under load
- [ ] **Streaming responses** — stream tokens from both backends for faster perceived latency

---

## 🛠️ Tech Stack

| Component         | Technology                                                     |
|-------------------|----------------------------------------------------------------|
| **Language**       | Python 3.10+                                                  |
| **Web Framework**  | FastAPI + Uvicorn                                             |
| **Local LLM**      | Ollama + Qwen3 8B                                            |
| **Cloud LLM**      | Google Gemini Flash (free tier)                               |
| **Router Model**   | Qwen3 1.7B (local, via Ollama)                               |
| **API Client**     | OpenAI Python SDK (universal client for both backends)        |
| **Config**         | python-dotenv (`.env` file)                                   |
| **Terminal Output** | Rich (colored, formatted terminal output)                    |
| **Frontend**       | Vanilla HTML/CSS/JS (dark theme, glassmorphism, animations)   |

---

## 📝 License

This project is open source and available under the [MIT License](LICENSE).
