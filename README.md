# Research Agent — Multi-Source Parallel Research

A LangGraph agent that researches a question across Google, Bing and Reddit **in parallel**, reads the Reddit threads worth reading, analyses each source separately, and synthesises one grounded answer — streamed to the browser live over SSE as each stage completes.

`LangGraph · LangChain · OpenAI · Bright Data · FastAPI · SSE`

---

## Overview

Ask "what's the best budget mechanical keyboard?" and a single search gives you SEO listicles. The genuinely useful answer is usually split: specs and reviews sit on the open web, while honest long-term opinions sit in Reddit comment threads.

This agent queries all three sources concurrently, uses a cheap model to pick which Reddit threads actually contain substance, pulls those comment threads, analyses each source in its own context, and only then asks a stronger model to reconcile them into one answer.

The whole run streams to the browser as it happens — you watch each search land, each analysis finish, and the synthesis assemble, rather than staring at a spinner for a minute.

---

## Architecture

```mermaid
flowchart TD
    S([START]) --> G[google_search]
    S --> B[bing_search]
    S --> R[reddit_search]

    G --> F[analyze_reddit_posts<br/>gpt-4o-mini · structured output<br/>picks worthwhile threads]
    B --> F
    R --> F

    F --> RP[retrieve_reddit_posts<br/>fetch comment threads]

    RP --> AG[analyze_google_results<br/>gpt-4o-mini]
    RP --> AB[analyze_bing_results<br/>gpt-4o-mini]
    RP --> AR[analyze_reddit_results<br/>gpt-4o-mini]

    AG --> SY[synthesize_analyses<br/>gpt-4o]
    AB --> SY
    AR --> SY

    SY --> E([END])
```

Two fan-out/fan-in stages. LangGraph runs the three searches concurrently because they share no state, joins them at the Reddit filter, then fans out again so each source is analysed in isolation before synthesis. Analysing sources separately keeps one noisy source from dominating a single large prompt.

### Model tiering

| Stage | Model | Why |
|---|---|---|
| Reddit URL selection | `gpt-4o-mini` + structured output | A filtering decision over titles and URLs — cheap, and schema-constrained via Pydantic |
| Per-source analysis | `gpt-4o-mini` | Summarising retrieved text, run three times per question |
| Final synthesis | `gpt-4o` | The one step that must reconcile conflicting sources and weigh credibility |

Four of the five LLM calls run on the cheap model; the expensive one runs once, where reasoning quality actually changes the answer.

---

## Live Streaming

`server.py` runs the graph with `graph.stream(stream_mode="updates")` inside a thread pool and bridges each node completion onto an asyncio queue with `loop.call_soon_threadsafe`, so a synchronous LangGraph run can feed an async SSE response without blocking the event loop.

Emitted events:

| Event | Payload |
|---|---|
| `session_start` | session id, question, timestamp |
| `node_start` | node, phase, human-readable label |
| `node_complete` | node + per-node stats (result counts, URLs selected, comments retrieved, analysis text) |
| `stats_update` | running totals once gathering finishes |
| `heartbeat` | every 15s |
| `error` | message |
| `stream_end` | total duration |

Reddit dataset jobs are asynchronous on Bright Data's side and are polled until ready, so a run can take a while. The 15-second heartbeat exists specifically to stop proxies dropping the connection during those long waits.

---

## Data Sources

Retrieval goes through [Bright Data](https://brightdata.com/):

| Source | Method |
|---|---|
| Google | SERP request with `brd_json=1`, returning structured knowledge panel + organic results |
| Bing | Same path, different engine |
| Reddit posts | Datasets API v3 — keyword discovery, trigger → poll snapshot → download |
| Reddit comments | Datasets API v3 — per-URL comment retrieval for the selected threads |

`snapshot_operations.py` handles the trigger/poll/download cycle the datasets API requires.

---

## Stack

| Layer | Technology |
|---|---|
| Orchestration | LangGraph `StateGraph` with parallel edges |
| LLM | OpenAI `gpt-4o` + `gpt-4o-mini` via `init_chat_model` |
| Structured output | Pydantic model bound with `with_structured_output` |
| Retrieval | Bright Data SERP API + Datasets API v3 |
| API | FastAPI |
| Streaming | `sse-starlette` `EventSourceResponse` |
| Frontend | Single HTML page, vanilla JS `EventSource` |
| Packaging | `uv`, Python 3.13 |

---

## Project Structure

```
├── main.py                  StateGraph definition, nodes, model tiering, CLI entry
├── server.py                FastAPI app, SSE generator, node→event mapping
├── prompts.py               prompt builders for each analysis + synthesis step
├── web_operations.py        Bright Data SERP and Reddit dataset calls
├── snapshot_operations.py   dataset snapshot polling and download
├── templates/index.html     research terminal UI
├── pyproject.toml           dependencies (uv)
└── .env.example
```

---

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | The research terminal UI |
| `POST` | `/research` | Submit a question, returns a `session_id` |
| `GET` | `/stream/{session_id}` | SSE stream of the run |
| `GET` | `/health` | Liveness |

The two-step submit-then-stream split exists because `EventSource` can only issue GET requests — the question is stashed against a session id first, then streamed.

---

## Getting Started

**Prerequisites** — Python 3.13, an OpenAI API key, and a Bright Data account with a SERP zone named `research_agent`.

```bash
# with uv (recommended — pyproject.toml and uv.lock are committed)
uv sync

# or with pip
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .

cp .env.example .env             # add both keys
```

**Web UI**

```bash
uv run server.py                 # http://localhost:8000
```

**CLI**

```bash
uv run main.py                   # interactive prompt, type 'exit' to quit
```

### Environment variables

| Variable | Required | Purpose |
|---|:--:|---|
| `OPENAI_API_KEY` | yes | Analysis and synthesis |
| `BRIGHTDATA_API_KEY` | yes | SERP and Reddit retrieval |

---

## Engineering Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Parallel searches | Three edges from `START` | The searches are independent; running them serially would triple latency for no benefit |
| Analyse per source, then synthesise | Fan-out then fan-in | One combined prompt lets a verbose source crowd out a better one; separate analyses keep each source's signal intact |
| Two model tiers | mini for filtering and analysis, 4o for synthesis | Only the reconciliation step needs the stronger model; this is where most of the cost is saved |
| Structured output for URL selection | Pydantic + `with_structured_output` | The filter must return a clean list of URLs, not prose that needs parsing |
| Reddit as a first-class source | Dedicated search, filter and comment retrieval | Comment threads carry the lived-experience answers that SEO pages don't |
| Thread pool + `call_soon_threadsafe` | Bridge sync graph to async SSE | `graph.stream` is synchronous; running it inline would block the event loop and stall the stream |
| Heartbeat every 15s | Keepalive | Bright Data dataset polls can outlast a proxy idle timeout |

---

## Current Limitations

- **Sessions are stored in a module-level dict and never evicted**, so memory grows with every question over the process lifetime, and sessions are lost on restart.
- **No authentication or rate limiting.** Every question spends both OpenAI and Bright Data credits, so do not expose this publicly as-is.
- **Reconnects do not resume.** `EventSource` retries automatically, but a reconnect re-invokes the generator and starts a fresh graph run.
- **No retry on retrieval failure.** `_make_api_request` catches the error, logs it, and returns `None`; the affected source then contributes nothing.
- **A failed source is not surfaced to the user** — synthesis proceeds with whatever arrived.
- **Latency is dominated by Bright Data polling**, not by the model. Runs commonly take tens of seconds.
- **Bright Data specifics are hardcoded** — dataset ids and the `research_agent` zone name are literals in `web_operations.py`.
- **The final answer does not cite specific sources**, so individual claims are not traceable back to a URL.
- **No tests and no CI.**

## Possible Improvements

- Evict sessions after streaming, or move them to a TTL store
- Surface per-source failures in the UI instead of silently degrading
- Retry with backoff around Bright Data calls
- Return source URLs alongside the synthesised answer so claims are checkable
- Cache identical questions to avoid repaying retrieval cost
- Make dataset ids and the zone name configurable
