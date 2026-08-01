import asyncio
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

load_dotenv()

from main import graph  # noqa: E402 — must be after load_dotenv

app = FastAPI(title="Research Terminal")
executor = ThreadPoolExecutor(max_workers=4)
TEMPLATES_DIR = Path(__file__).parent / "templates"

# session_id → question
sessions: dict[str, str] = {}

# ── Node metadata ──────────────────────────────────────────────────────────────

NODE_PHASES = {
    "google_search":           "search",
    "bing_search":             "search",
    "reddit_search":           "search",
    "analyze_reddit_posts":    "reddit",
    "retrieve_reddit_posts":   "reddit",
    "analyze_google_results":  "analysis",
    "analyze_bing_results":    "analysis",
    "analyze_reddit_results":  "analysis",
    "synthesize_analyses":     "synthesis",
}

NODE_LABELS = {
    "google_search":           "Searching Google",
    "bing_search":             "Searching Bing",
    "reddit_search":           "Searching Reddit",
    "analyze_reddit_posts":    "Filtering Reddit URLs",
    "retrieve_reddit_posts":   "Retrieving Comments",
    "analyze_google_results":  "Analyzing Google",
    "analyze_bing_results":    "Analyzing Bing",
    "analyze_reddit_results":  "Analyzing Reddit",
    "synthesize_analyses":     "Synthesizing All Sources",
}

SEARCH_NODES   = {"google_search", "bing_search", "reddit_search"}
ANALYSIS_NODES = {"analyze_google_results", "analyze_bing_results", "analyze_reddit_results"}

# ── Payload extraction ─────────────────────────────────────────────────────────

def extract_payload(node_name: str, state_update: dict) -> dict:
    if node_name == "google_search":
        results = state_update.get("google_results") or {}
        organic = results.get("organic", []) if isinstance(results, dict) else []
        return {"result_count": len(organic)}

    if node_name == "bing_search":
        results = state_update.get("bing_results") or {}
        organic = results.get("organic", []) if isinstance(results, dict) else []
        return {"result_count": len(organic)}

    if node_name == "reddit_search":
        results = state_update.get("reddit_results") or {}
        posts = results.get("total_found", 0) if isinstance(results, dict) else 0
        return {"posts_found": posts}

    if node_name == "analyze_reddit_posts":
        urls = state_update.get("selected_reddit_urls") or []
        return {"urls_selected": len(urls)}

    if node_name == "retrieve_reddit_posts":
        post_data = state_update.get("reddit_post_data") or {}
        retrieved = post_data.get("total_retrieved", 0) if isinstance(post_data, dict) else 0
        return {"comments_retrieved": retrieved}

    if node_name == "analyze_google_results":
        return {"analysis": state_update.get("google_analysis", "") or ""}

    if node_name == "analyze_bing_results":
        return {"analysis": state_update.get("bing_analysis", "") or ""}

    if node_name == "analyze_reddit_results":
        return {"analysis": state_update.get("reddit_analysis", "") or ""}

    if node_name == "synthesize_analyses":
        return {"final_answer": state_update.get("final_answer", "") or ""}

    return {}

class ResearchRequest(BaseModel):
    question: str

# ── Helpers ────────────────────────────────────────────────────────────────────

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def sse_event(event: str, data: dict) -> dict:
    return {"event": event, "data": json.dumps(data)}

def node_start_evt(node: str) -> dict:
    return sse_event("node_start", {
        "node":      node,
        "phase":     NODE_PHASES.get(node, ""),
        "label":     NODE_LABELS.get(node, node),
        "timestamp": now_iso(),
    })

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
def index():
    return HTMLResponse((TEMPLATES_DIR / "index.html").read_text(encoding="utf-8"))

@app.post("/research")
def start_research(req: ResearchRequest):
    sid = str(uuid.uuid4())
    sessions[sid] = req.question
    return {"session_id": sid}

@app.get("/stream/{session_id}")
async def stream_research(session_id: str):
    question = sessions.get(session_id, "")
    return EventSourceResponse(generate(session_id, question))

@app.get("/health")
def health():
    return {"status": "ok"}

# ── SSE Generator ──────────────────────────────────────────────────────────────

async def generate(session_id: str, question: str):
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()
    start_time = time.time()

    # Running stats
    stats = {"posts_found": 0, "urls_selected": 0, "comments_retrieved": 0}

    # State flags for emitting node_start exactly once per node group
    search_completed: set[str] = set()
    analysis_started  = False
    synthesis_started = False

    # ── 1. Session start ───────────────────────────────────────
    yield sse_event("session_start", {
        "session_id": session_id,
        "question":   question,
        "timestamp":  now_iso(),
    })

    # ── 2. Immediately signal all three searches are starting ──
    for node in ["google_search", "bing_search", "reddit_search"]:
        yield node_start_evt(node)

    # ── 3. Heartbeat to keep connection alive during long BrightData polls ──
    async def send_heartbeats():
        while True:
            await asyncio.sleep(15)
            await queue.put({"_t": "heartbeat"})

    hb_task = asyncio.create_task(send_heartbeats())

    # ── 4. Run graph in thread pool ────────────────────────────
    def run_graph():
        try:
            initial_state = {
                "messages":             [{"role": "user", "content": question}],
                "user_question":        question,
                "google_results":       None,
                "bing_results":         None,
                "reddit_results":       None,
                "selected_reddit_urls": None,
                "reddit_post_data":     None,
                "google_analysis":      None,
                "bing_analysis":        None,
                "reddit_analysis":      None,
                "final_answer":         None,
            }
            for chunk in graph.stream(initial_state, stream_mode="updates"):
                for node_name, state_update in chunk.items():
                    payload = extract_payload(node_name, state_update)
                    loop.call_soon_threadsafe(queue.put_nowait, {
                        "_t":      "node_complete",
                        "node":    node_name,
                        "payload": payload,
                    })
        except Exception as exc:
            loop.call_soon_threadsafe(queue.put_nowait, {
                "_t":     "error",
                "message": str(exc),
            })
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, None)  # sentinel

    loop.run_in_executor(executor, run_graph)

    # ── 5. Consume queue and emit SSE events ───────────────────
    while True:
        item = await queue.get()

        if item is None:
            break

        t = item["_t"]

        if t == "heartbeat":
            yield sse_event("heartbeat", {"ts": now_iso()})
            continue

        if t == "error":
            yield sse_event("error", {"message": item["message"], "timestamp": now_iso()})
            continue

        # t == "node_complete"
        node    = item["node"]
        payload = item["payload"]

        # Update running stats
        if "posts_found"        in payload: stats["posts_found"]        = payload["posts_found"]
        if "urls_selected"      in payload: stats["urls_selected"]      = payload["urls_selected"]
        if "comments_retrieved" in payload: stats["comments_retrieved"] = payload["comments_retrieved"]

        # Emit node_complete
        yield sse_event("node_complete", {
            "node":      node,
            "phase":     NODE_PHASES.get(node, ""),
            "label":     NODE_LABELS.get(node, node),
            "payload":   payload,
            "timestamp": now_iso(),
        })

        # ── Emit next node_start events at the right moments ──
        if node in SEARCH_NODES:
            search_completed.add(node)
            if len(search_completed) == 1:
                # First search done → signal Reddit filter is about to run
                yield node_start_evt("analyze_reddit_posts")

        elif node == "analyze_reddit_posts":
            yield node_start_evt("retrieve_reddit_posts")

        elif node == "retrieve_reddit_posts":
            # All data gathered — emit stats and start analysis
            yield sse_event("stats_update", {**stats, "sources_analyzed": 3})
            if not analysis_started:
                analysis_started = True
                for n in ["analyze_google_results", "analyze_bing_results", "analyze_reddit_results"]:
                    yield node_start_evt(n)

        elif node in ANALYSIS_NODES:
            if not synthesis_started:
                synthesis_started = True
                yield node_start_evt("synthesize_analyses")

    hb_task.cancel()

    # ── 6. Stream end ──────────────────────────────────────────
    yield sse_event("stream_end", {
        "session_id":       session_id,
        "duration_seconds": round(time.time() - start_time, 1),
        "timestamp":        now_iso(),
    })


if __name__ == "__main__":
    import uvicorn
    # Import string rather than the app object — uvicorn silently disables
    # reload when handed an instance.
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
