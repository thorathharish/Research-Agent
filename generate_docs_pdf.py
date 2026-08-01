"""Generates the comprehensive technical documentation PDF."""
from fpdf import FPDF
from fpdf.enums import XPos, YPos

OUTPUT = "Research_Agent_Technical_Documentation.pdf"

CONTENT = [

# ── TITLE ─────────────────────────────────────────────────────────────────────
("title", "Advanced Langflow Web Agent"),
("subtitle", "Comprehensive Technical Documentation"),
("spacer", 8),

# ── SECTION 1 ─────────────────────────────────────────────────────────────────
("section", "1. Project Overview"),

("heading2", "What is this project?"),
("body", "The Advanced Langflow Web Agent is a full-stack AI-powered research application. You ask it a question in plain English -- like \"What is the best Python web framework in 2025?\" -- and it automatically searches Google, Bing, and Reddit simultaneously, reads and analyzes results from each source using AI, and delivers a synthesized, comprehensive answer in a beautiful real-time web interface."),

("heading2", "What problem does it solve?"),
("body", "Manual research is slow and fragmented. You open multiple browser tabs, skim dozens of pages, cross-reference Reddit threads, and then try to synthesize it all yourself. This project automates that entire workflow in under a minute."),
("body", "It solves three specific pain points:"),
("bullet", "Multi-source coverage -- Google gives authoritative results; Bing adds complementary angles; Reddit adds real human experience and community consensus. No single source is complete alone."),
("bullet", "AI-powered synthesis -- Raw search results are noise. This agent filters, analyzes, and synthesizes them into a structured, readable answer."),
("bullet", "Real-time transparency -- Unlike a black-box chatbot, you can watch the pipeline execute step by step in the browser as it happens."),

("heading2", "Real-world use cases"),
("bullet", "Researching which technology/tool/library to use for a project"),
("bullet", "Competitive analysis and market research"),
("bullet", "Fact-checking across multiple sources"),
("bullet", "Technical question answering with community validation"),
("bullet", "Academic or professional research acceleration"),

("heading2", "Type of application"),
("body", "This is a full-stack AI research agent with:"),
("bullet", "A Python backend orchestrating multi-step LLM workflows"),
("bullet", "A FastAPI HTTP server with real-time Server-Sent Events (SSE)"),
("bullet", "A single-page web frontend with live pipeline visualization"),
("bullet", "A CLI mode for terminal-based interaction"),

# ── SECTION 2 ─────────────────────────────────────────────────────────────────
("section", "2. Architecture & Flow"),

("heading2", "High-Level Architecture"),
("body", "The project follows a graph-based stateful pipeline architecture -- not traditional MVC or microservices. The core is a directed acyclic graph (DAG) where each node is a processing step and state flows between them."),

("heading2", "Execution Layers"),
("bullet", "Layer 1 -- User Interface: Browser SPA (index.html) receives live updates via SSE stream"),
("bullet", "Layer 2 -- FastAPI Web Server (server.py): Accepts HTTP POST /research, manages sessions, emits SSE via GET /stream/{id}"),
("bullet", "Layer 3 -- LangGraph Pipeline (main.py): 9-node directed graph with parallel and sequential stages"),
("bullet", "Layer 4 -- External Services: BrightData API (web scraping) + OpenAI API (GPT-4o / GPT-4o-mini)"),

("heading2", "Pipeline Graph Flow"),
("code",
"""START
  ├─> google_search  ──────────────────────────────────> analyze_google_results
  ├─> bing_search    ──────────────────────────────────> analyze_bing_results
  └─> reddit_search ──> analyze_reddit_posts
                             └─> retrieve_reddit_posts ──> analyze_reddit_results
                                                               │
                                              ┌────────────────┘
                                              ▼
                                     synthesize_analyses
                                              │
                                             END"""),

("heading2", "Request -> Processing -> Response Flow"),
("body", "Step 1: User submits a query -- The browser sends POST /research with the question. The server generates a unique session_id and returns it immediately."),
("body", "Step 2: SSE connection opens -- The browser opens GET /stream/{session_id}. This is a persistent HTTP connection that stays open -- the server sends events down it as the pipeline runs."),
("body", "Step 3: Graph executes in background thread -- FastAPI uses Python's ThreadPoolExecutor to run the LangGraph pipeline without blocking the async event loop. As each node completes, it pushes events to an asyncio.Queue."),
("body", "Step 4: Parallel searches (Phase 1) -- Three nodes fire simultaneously: google_search, bing_search, and reddit_search."),
("body", "Step 5: Reddit post processing (Phase 2, sequential) -- Reddit search returns post metadata. The agent uses GPT-4o-mini to select the most relevant URLs, then fetches full comment threads for them."),
("body", "Step 6: Parallel analysis (Phase 3) -- Three analysis nodes fire simultaneously. GPT-4o-mini reads each source's raw results and extracts key insights."),
("body", "Step 7: Final synthesis (Phase 4) -- GPT-4o (the larger model) receives all three analyses and synthesizes a single comprehensive answer in Markdown format."),
("body", "Step 8: Answer delivered -- The stream_end SSE event carries the final answer to the browser, where it is rendered as formatted Markdown."),

# ── SECTION 3 ─────────────────────────────────────────────────────────────────
("section", "3. Core Logic Explanation"),

("heading2", "The State Machine"),
("body", "The entire pipeline communicates through a shared State dictionary (TypedDict). Think of it as a whiteboard everyone can read and write:"),
("code",
"""class State(TypedDict):
    messages: Annotated[list, add_messages]   # Conversation history
    user_question: str | None                  # Input query
    google_results: str | None                 # Raw Google SERP data
    bing_results: str | None                   # Raw Bing SERP data
    reddit_results: str | None                 # Reddit post metadata
    selected_reddit_urls: list[str] | None     # LLM-filtered URLs
    reddit_post_data: list | None              # Full comment threads
    google_analysis: str | None                # LLM-analyzed Google text
    bing_analysis: str | None                  # LLM-analyzed Bing text
    reddit_analysis: str | None                # LLM-analyzed Reddit text
    final_answer: str | None                   # Final synthesized answer"""),
("body", "Each node reads from the state, does its work, and returns only the fields it updated. LangGraph merges them back automatically."),

("heading2", "The 9 Nodes Explained"),
("body", "Node 1 -- google_search: Calls serp_search(query, engine=\"google\") from web_operations.py. This hits BrightData's proxy API, which fetches a real Google search results page and returns structured JSON with a knowledge panel and organic results list."),
("body", "Node 2 -- bing_search: Same as above but with engine=\"bing\". The dual-search approach is intentional: Google and Bing have different ranking algorithms and index different pages, so querying both improves coverage."),
("body", "Node 3 -- reddit_search: Calls reddit_search_api(keyword) which triggers BrightData's Reddit dataset discovery (async job), polls poll_snapshot_status() every 2 seconds for up to 2 minutes, downloads the snapshot, and returns parsed post data."),
("body", "Node 4 -- analyze_reddit_posts: Uses GPT-4o-mini with structured output (Pydantic) to select the most relevant Reddit URLs from the search results. The LLM reads post titles, scores, and subreddit context, then returns a validated list of 3-5 URLs to deep-dive into."),
("body", "Node 5 -- retrieve_reddit_posts: Fetches full comment threads for the selected URLs via BrightData's comment-retrieval dataset. This is where you get actual community discussion -- upvoted comments, expert replies, debate threads."),
("body", "Nodes 6-8 -- analyze_google/bing/reddit_results: Each sends raw source data + the original question to GPT-4o-mini with a carefully engineered prompt. Google prompt focuses on authoritative sources and verified statistics; Bing on complementary angles and recent news; Reddit on real user experiences and community consensus. Each returns a 200-500 word analytical summary."),
("body", "Node 9 -- synthesize_analyses: Sends all three analyses + the original question to GPT-4o. The synthesis prompt instructs it to identify common themes, note contradictions, cite sources inline, and structure the answer with headers and lists. Returns a full Markdown document."),

("heading2", "The BrightData Async Polling Pattern"),
("code",
"""trigger_snapshot()  ->  snapshot_id
    ↓
while not ready:
    poll_snapshot_status(snapshot_id)
    wait 2 seconds
    if attempts > 60: raise TimeoutError
    ↓
download_snapshot(snapshot_id)"""),
("body", "The max_attempts=60 with delay=2 gives a 2-minute timeout. This pattern is ubiquitous in async API integrations (AWS jobs, Stripe webhooks, etc.)."),

("heading2", "SSE Streaming Mechanism"),
("body", "The graph runs in a thread (because it uses synchronous HTTP calls). As each LangGraph node completes, it puts an event dict into an asyncio.Queue. The async SSE generator reads from the queue and yields formatted SSE messages. The browser's EventSource API receives them and triggers JavaScript handlers."),
("body", "Each SSE event looks like:"),
("code",
"""event: node_complete
data: {"node": "google_search", "phase": "search", "payload": {...}}"""),

# ── SECTION 4 ─────────────────────────────────────────────────────────────────
("section", "4. Tech Stack & Concepts Used"),

("heading2", "LangGraph"),
("body", "What it is: A framework built on top of LangChain that lets you define AI workflows as directed graphs. Nodes are Python functions; edges define execution order and parallelism."),
("body", "Why used here: The research pipeline has clear stages with both sequential dependencies (reddit search -> URL selection -> comment retrieval) and parallel opportunities (all three searches, all three analyses). LangGraph handles this naturally. Without it, you would need to manually manage threads, shared state, and execution ordering."),
("body", "Advantage: The graph compiles to an optimized execution plan. Streaming support is built in -- graph.stream() yields events as each node completes."),

("heading2", "LangChain"),
("body", "What it is: The underlying LLM abstraction layer. init_chat_model(\"gpt-4o\") gives you a model-agnostic interface."),
("body", "Why used here: Primarily for init_chat_model() (which makes swapping models trivial), structured output with .with_structured_output(PydanticModel), and message formatting."),
("body", "Advantage: If OpenAI's API changes or you want to switch to Claude or Gemini, you change one string, not dozens of API calls."),

("heading2", "FastAPI"),
("body", "What it is: A modern Python web framework built on Starlette and Pydantic. Async-first with automatic OpenAPI documentation."),
("body", "Why used here: Two reasons. First, it handles the SSE streaming endpoint elegantly. Second, its async nature means it can serve hundreds of SSE connections without blocking while graph threads run in the background."),
("body", "Advantage over Flask: Flask is synchronous by default. For SSE streaming with concurrent connections, you would need Gevent or similar patches. FastAPI is async natively."),

("heading2", "BrightData"),
("body", "What it is: A commercial web scraping and data collection platform. Provides structured APIs for search engines, Reddit, and thousands of other sites without managing proxies, CAPTCHAs, or JavaScript rendering."),
("body", "Why used here: Google and Reddit actively block automated scraping. BrightData handles all the infrastructure complexity -- rotating proxies, browser fingerprinting, CAPTCHA solving -- so the agent gets clean structured JSON."),
("body", "Advantage: Reliability. Raw scraping against Google breaks constantly. BrightData's uptime SLA means the agent works predictably."),

("heading2", "OpenAI GPT-4o and GPT-4o-mini"),
("body", "What they are: Large language models by OpenAI. GPT-4o is the flagship high-intelligence model; GPT-4o-mini is faster and cheaper."),
("body", "Why both are used: Smart cost/quality tradeoff -- GPT-4o-mini handles intermediate tasks (URL selection, per-source analysis) while GPT-4o handles final synthesis where the highest reasoning quality is needed."),
("body", "Advantage: You get GPT-4o quality in the output while keeping API costs low by using mini for preprocessing."),

("heading2", "Server-Sent Events (SSE)"),
("body", "What it is: A web standard where the server pushes events to the browser over a single persistent HTTP connection. Simpler than WebSockets -- one-way only, auto-reconnects, text-based."),
("body", "Why used here: The pipeline is one-directional. SSE is exactly right for this -- no bidirectional communication needed."),
("body", "Advantage over WebSockets: Far simpler to implement and debug. Works through firewalls and proxies that block WebSockets. Browser's EventSource API auto-reconnects on drop."),

("heading2", "Pydantic"),
("body", "What it is: Python data validation library. Defines data schemas as classes with type annotations."),
("body", "Why used here: Two uses -- RedditURLAnalysis enforces that GPT-4o-mini returns a proper list of URLs, not freeform text; ResearchRequest validates incoming HTTP request body."),
("body", "Advantage: LLMs sometimes return malformed output. Pydantic + LangChain's .with_structured_output() makes LLMs reliably return machine-parseable data."),

("heading2", "UV (Package Manager)"),
("body", "What it is: A modern, extremely fast Python package manager written in Rust, replacing pip/virtualenv/poetry workflows."),
("body", "Why used here: Faster installs, better dependency resolution, reproducible environments via uv.lock."),

# ── SECTION 5 ─────────────────────────────────────────────────────────────────
("section", "5. Design Decisions (Very Important)"),

("heading2", "Why LangGraph instead of a simple chain or raw code?"),
("body", "A naive implementation would be a sequential Python script: search Google, wait, search Bing, wait, search Reddit, wait, analyze, synthesize. This is slow (sequential) and fragile (no state management)."),
("body", "LangGraph provides: Parallel fan-out (three searches fire simultaneously, cutting research time by ~3x), Typed shared state (all nodes read/write to a single typed dict -- no global variables), Stream events (every node completion is automatically streamable), and Graph visualization (the execution DAG is inspectable and debuggable)."),
("body", "Trade-off: LangGraph adds complexity and a learning curve. For a simple 2-step chain, it would be overkill. Here, with 9 nodes, parallelism, and streaming, it earns its place."),

("heading2", "Why BrightData instead of direct API calls?"),
("body", "Options considered: Tavily API (purpose-built for LLM agents, clean JSON, cheap -- but no Reddit support); SerpAPI (good Google coverage but Reddit is separate and expensive); Direct HTTP scraping (extremely brittle -- Google blocks it within hours); BrightData (covers Google, Bing, AND Reddit with a single API key, handles anti-bot measures professionally)."),
("body", "Trade-off: BrightData costs more and Reddit results come with async polling latency (10-30 seconds). But the unified API and reliability outweigh the cost for a production-quality agent."),

("heading2", "Why SSE over WebSockets?"),
("body", "WebSockets are bidirectional. The agent doesn't need that -- the browser only sends a question (via REST POST), then listens for updates. SSE is exactly right: simpler server code, native browser support, automatic reconnection, works through all proxies."),
("body", "Trade-off: If you ever need bidirectional communication (e.g., mid-research refinement), you would need to upgrade to WebSockets."),

("heading2", "Why GPT-4o for synthesis and GPT-4o-mini for analysis?"),
("body", "Synthesis is the hardest task: combining three different analyses that may contradict each other, identifying the most trustworthy information, and writing a coherent structured document. This requires GPT-4o's superior reasoning."),
("body", "URL selection and per-source analysis are simpler extraction tasks. GPT-4o-mini handles these accurately at roughly 10x lower cost and 3x higher speed."),

("heading2", "Why separate prompts.py?"),
("body", "Keeping all LLM prompts in one file -- separate from business logic -- is a deliberate engineering choice. Prompts are configuration, not code. When you want to tune the synthesis prompt without touching the graph logic, you edit one file. It also makes A/B testing prompts easier."),

# ── SECTION 6 ─────────────────────────────────────────────────────────────────
("section", "6. Alternative Approaches"),

("heading2", "Alternative 1: Tavily + LangChain (simpler stack)"),
("body", "Tavily is a search API purpose-built for LLM agents. A simpler version could use Tavily for Google/Bing results (single API call), PRAW (Reddit's official Python library) for Reddit, and a simple LangChain ReAct agent instead of LangGraph."),
("body", "Pros: Faster to build, cheaper, simpler codebase. Cons: Less real-time streaming control, no visual pipeline, PRAW requires OAuth, less raw result data. Better when: Building an internal tool, not a demo-quality product."),

("heading2", "Alternative 2: Celery + Redis (production async)"),
("body", "Instead of ThreadPoolExecutor, use Celery for background task execution with Redis as a message broker."),
("body", "Pros: Scales to multiple workers, task retry logic, persistent job state, monitoring dashboard. Cons: Significantly more infrastructure (Redis, Celery workers, flower monitoring), complex deployment. Better when: Multiple concurrent users in production with high throughput."),

("heading2", "Alternative 3: WebSockets for real-time"),
("body", "Replace SSE with WebSocket connections (FastAPI supports both)."),
("body", "Pros: Bidirectional -- user could send refinement queries mid-research, cancel research, etc. Cons: More complex, harder to debug, does not auto-reconnect. Better when: You need user interactivity during the pipeline run."),

("heading2", "Alternative 4: Simple sequential chain"),
("code",
"""google = search("google")
bing = search("bing")
reddit = search("reddit")
answer = llm.invoke(google + bing + reddit)"""),
("body", "Pros: Dead simple, no dependencies. Cons: 3x slower (sequential), no streaming, no state management. Better when: Building a prototype or personal script."),

("heading2", "Alternative 5: LangChain Agents (ReAct pattern)"),
("body", "Let an LLM decide dynamically which tools to call and in what order (ReAct: Reason + Act)."),
("body", "Pros: Adaptive -- could decide to search more sources or skip Reddit if not relevant. Cons: Less predictable, harder to stream, non-deterministic execution order, harder to build a UI around. Better when: Open-ended research where the steps are not fixed in advance."),

# ── SECTION 7 ─────────────────────────────────────────────────────────────────
("section", "7. Code Quality & Improvements"),

("heading2", "What's done well"),
("body", "Separation of concerns: The codebase is cleanly modular -- prompts.py (all LLM prompts), web_operations.py (all external API calls), snapshot_operations.py (polling logic), main.py (pure graph orchestration), server.py (pure HTTP/SSE layer). If BrightData's API changes, you touch only web_operations.py."),
("body", "Smart model selection: Using GPT-4o-mini for intermediate steps is both a cost optimization and good architecture -- it shows the author understood where quality matters vs. where speed matters."),
("body", "SSE heartbeat: The server sends a heartbeat every 15 seconds to keep the SSE connection alive through proxies and load balancers that might timeout idle connections. This is a production-quality detail most tutorials miss."),
("body", "Structured LLM output: Using Pydantic for the Reddit URL selection ensures the LLM cannot return a random string -- it must return a validated list. This makes the pipeline reliable."),

("heading2", "Potential Improvements"),
("body", "1. No error handling in web_operations.py -- If BrightData returns an error or the snapshot times out, the current code returns None and the graph node quietly fails. This should be caught and logged explicitly with retry logic or graceful user notification."),
("body", "2. Synchronous HTTP calls inside an async server -- The requests library is synchronous. Using httpx with async would be more efficient, especially for the parallel search phase."),
("body", "3. No rate limiting -- The /research endpoint has no rate limiting. A user could spam requests, triggering hundreds of BrightData and OpenAI API calls simultaneously. Adding slowapi would protect API quotas and costs."),
("body", "4. No test suite -- There are no unit or integration tests. Key things to test: prompt formatting functions in prompts.py, payload extraction logic in server.py, and BrightData polling loop mock behavior."),
("body", "5. API keys exposed in .env -- The .env file contains real API keys. These should be in a secrets manager or at minimum excluded from any version control system via .gitignore."),
("body", "6. Reddit polling blocks the thread -- poll_snapshot_status() uses time.sleep(2) in a loop, wasting a thread for up to 2 minutes. Using async polling with asyncio.sleep would be more efficient."),
("body", "7. No session cleanup -- active_sessions dict in server.py stores queues for each session with no TTL or cleanup mechanism. Long-running servers will accumulate stale session entries in memory."),

# ── SECTION 8 ─────────────────────────────────────────────────────────────────
("section", "8. Deployment & Execution"),

("heading2", "Prerequisites"),
("bullet", "Python 3.13+"),
("bullet", "uv package manager (or standard pip)"),
("bullet", "BrightData account with API key"),
("bullet", "OpenAI account with API key"),

("heading2", "Environment Setup"),
("code",
"""# 1. Navigate to project directory
cd Advanced-Langflow-Web-Agent

# 2. Create virtual environment and install dependencies
uv sync
# or with pip:
pip install -e .

# 3. Configure environment variables -- edit .env file:
BRIGHTDATA_API_KEY=your_brightdata_key_here
OPENAI_API_KEY=your_openai_key_here"""),

("heading2", "Running the Web Server"),
("code",
"""# Option A: Direct Python
python server.py

# Option B: Uvicorn with auto-reload (development)
uvicorn server:app --reload --host 0.0.0.0 --port 8000

# Option C: Via uv
uv run server.py

# Then open: http://localhost:8000"""),

("heading2", "Running CLI Mode"),
("code",
"""python main.py
# or
uv run main.py
# Type your question at the prompt. Type 'exit' to quit."""),

("heading2", "Deployment Strategy (Production)"),
("body", "Not explicitly configured, but the natural deployment path would be:"),
("bullet", "Container: Dockerfile with Python 3.13-slim, uv sync, uvicorn server:app --host 0.0.0.0 --port 8000"),
("bullet", "Platform: Any container host (Railway, Render, AWS ECS, Google Cloud Run)"),
("bullet", "Secrets: Environment variables injected at runtime via platform secrets manager"),
("bullet", "Scaling: Single instance -- stateful in-memory sessions require Redis for horizontal scaling"),

# ── SECTION 9 ─────────────────────────────────────────────────────────────────
("section", "9. Concepts to Learn from This Project"),

("heading2", "1. LLM Orchestration with LangGraph"),
("body", "How to model complex AI workflows as directed graphs. How nodes share state. How to enable parallelism in AI pipelines. How add_messages automatically accumulates conversation history."),

("heading2", "2. Prompt Engineering"),
("body", "How to write prompts that extract specific types of information (Google vs Bing vs Reddit have different prompt strategies). How system vs user messages work. How to guide LLMs toward structured, reliable outputs."),

("heading2", "3. Structured LLM Output (Pydantic)"),
("body", "How to make LLMs return machine-parseable data instead of freeform text. How .with_structured_output() works under the hood (function calling / JSON mode). Why this is critical for multi-step pipelines."),

("heading2", "4. Server-Sent Events (SSE)"),
("body", "How to implement real-time server-to-client streaming in web apps. The difference between SSE, WebSockets, and long-polling. How to bridge synchronous background threads with async SSE generators using queues."),

("heading2", "5. Async Programming in Python"),
("body", "How FastAPI handles concurrent connections without blocking. The difference between asyncio (cooperative) and ThreadPoolExecutor (preemptive). Why you need a thread pool when you have synchronous blocking I/O (like requests)."),

("heading2", "6. API Integration Patterns"),
("body", "How to integrate with async/snapshot-based APIs (trigger -> poll -> download). How to write resilient HTTP clients with proper timeout handling. How to abstract external API calls behind a clean interface."),

("heading2", "7. Frontend Real-Time UI"),
("body", "How EventSource API works in the browser. How to build a pipeline visualization that updates live. How to implement typewriter animations, counter animations, and Markdown rendering in vanilla JavaScript."),

("heading2", "8. Cost-Aware AI Architecture"),
("body", "How to use cheaper/faster models for intermediate steps and reserve expensive models for the final high-quality output. How parallelism reduces total latency."),

# ── SECTION 10 ────────────────────────────────────────────────────────────────
("section", "10. Summary -- Simple Explanation"),

("body", "Imagine you have a really smart research assistant. You ask them a question, and instead of just Googling it once, they simultaneously search Google, Bing, and Reddit. Then they read through all the results -- Google's official sources, Bing's alternative angles, and Reddit's real human opinions and experiences. They take notes on what they learned from each source. Finally, they sit down with all their notes and write you a comprehensive, structured answer that combines everything, noting where sources agree and where they disagree."),
("body", "That is exactly what this project does -- but with AI."),

("heading2", "The flow, in simple terms"),
("bullet", "You type a question on the website"),
("bullet", "The server says \"got it!\" and immediately starts working"),
("bullet", "Three AI-powered searches fire at the same time (Google, Bing, Reddit)"),
("bullet", "The AI picks the best Reddit posts to read in depth"),
("bullet", "Three AI \"readers\" analyze each source independently"),
("bullet", "One final AI synthesizes everything into a complete answer"),
("bullet", "Your browser shows you each step happening live, then displays the answer"),

("heading2", "The technology, in simple terms"),
("bullet", "LangGraph = the project manager that coordinates all the steps and decides what happens in what order"),
("bullet", "BrightData = the web scraper that can actually read Google, Bing, and Reddit without getting blocked"),
("bullet", "GPT-4o = the brilliant AI writer who synthesizes the final answer"),
("bullet", "FastAPI = the web server that takes your question and sends back live updates"),
("bullet", "SSE = the technology that lets the server continuously push updates to your browser in real-time (like a live sports ticker)"),

("body", "The result is a research agent that would take a human 20-30 minutes of work, compressed into about 60 seconds, displayed with full transparency so you can watch exactly what it is doing."),
]


class DocPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)
        self.set_margins(20, 20, 20)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, "Advanced Langflow Web Agent -- Technical Documentation", align="L",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(200, 200, 200)
        self.line(20, self.get_y(), self.w - 20, self.get_y())
        self.ln(3)
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")
        self.set_text_color(0, 0, 0)

    def add_title_page(self, title, subtitle):
        self.add_page()
        self.ln(30)
        # Title
        self.set_font("Helvetica", "B", 28)
        self.set_text_color(15, 15, 80)
        self.multi_cell(0, 12, title, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)
        # Subtitle
        self.set_font("Helvetica", "", 14)
        self.set_text_color(80, 80, 80)
        self.multi_cell(0, 8, subtitle, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(12)
        # Divider
        self.set_draw_color(15, 15, 80)
        self.set_line_width(0.8)
        self.line(40, self.get_y(), self.w - 40, self.get_y())
        self.set_line_width(0.2)
        self.ln(12)
        # Meta info
        self.set_font("Helvetica", "", 10)
        self.set_text_color(100, 100, 100)
        self.multi_cell(0, 6,
            "Project: ai-search-agent  |  Stack: LangGraph . FastAPI . BrightData . GPT-4o\n"
            "Python: 3.13+  |  Type: Full-Stack AI Research Agent",
            align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)

    def add_section(self, text):
        if self.get_y() > self.h - 60:
            self.add_page()
        else:
            self.ln(8)
        self.set_fill_color(15, 15, 80)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 13)
        self.cell(0, 9, f"  {self._clean(text)}", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        self.ln(4)

    def add_heading2(self, text):
        self.ln(3)
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(15, 15, 80)
        self.multi_cell(0, 7, self._clean(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        self.ln(1)

    @staticmethod
    def _clean(text):
        # Map common unicode to ASCII equivalents, then drop anything else
        replacements = {
            "\u2014": "--", "\u2013": "-",
            "\u2018": "'", "\u2019": "'",
            "\u201c": '"', "\u201d": '"',
            "\u2022": "*", "\u2023": "*",
            "\u2192": "->", "\u2190": "<-", "\u21d2": "=>",
            "\u25ba": ">", "\u25bc": "v", "\u25b2": "^",
            "\u2714": "v", "\u2718": "x",
            "\u251c": "|", "\u2514": "\\", "\u2502": "|",
            "\u2500": "-", "\u253c": "+", "\u2510": ".",
            "\u250c": ".", "\u2518": "'", "\u252c": "-",
            "\u2534": "-", "\u2524": "|", "\u251d": "|",
            "\u254c": "-", "\u2550": "=", "\u2560": "|",
            "\u255e": "|", "\u2561": "|", "\u256c": "+",
            "\u25bc": "v", "\u25b6": ">", "\u25c0": "<",
            "\u2190": "<-", "\u2191": "^", "\u2193": "v",
            "\u25cf": "*", "\u25cb": "o", "\u25a0": "#",
            "\u2605": "*", "\u2606": "*",
            "\u00e9": "e", "\u00e8": "e", "\u00ea": "e",
            "\u00e0": "a", "\u00e2": "a",
            "\u00f3": "o", "\u00f4": "o",
            "\u00fc": "u", "\u00fb": "u",
            "\u00b7": ".", "\u00b0": "deg",
            "\u00ae": "(R)", "\u00a9": "(C)", "\u2122": "(TM)",
            "\u00d7": "x", "\u00f7": "/",
            "\u03b1": "alpha", "\u03b2": "beta", "\u03bb": "lambda",
        }
        for src, dst in replacements.items():
            text = text.replace(src, dst)
        # Final safety: drop anything still outside latin-1
        return text.encode("latin-1", errors="replace").decode("latin-1")

    def add_body(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6, self._clean(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)
        self.set_text_color(0, 0, 0)

    def add_bullet(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        x = self.get_x()
        y = self.get_y()
        self.set_xy(x + 4, y)
        self.cell(6, 6, "*")
        self.set_xy(x + 10, y)
        self.multi_cell(self.w - self.r_margin - x - 10, 6, self._clean(text),
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)

    def add_code(self, text):
        self.ln(2)
        self.set_fill_color(240, 240, 248)
        self.set_draw_color(180, 180, 210)
        self.set_font("Courier", "", 8)
        self.set_text_color(20, 20, 100)
        lines = text.strip().split("\n")
        pad = 4
        box_h = len(lines) * 5 + pad * 2
        x, y = self.get_x(), self.get_y()
        usable_w = self.w - self.l_margin - self.r_margin
        if y + box_h > self.h - 20:
            self.add_page()
            y = self.get_y()
        self.rect(x, y, usable_w, box_h, style="FD")
        self.set_xy(x + pad, y + pad)
        for line in lines:
            self.cell(usable_w - pad * 2, 5, self._clean(line), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_x(x + pad)
        self.set_text_color(0, 0, 0)
        self.set_draw_color(0, 0, 0)
        self.ln(3)

    def add_spacer(self, h):
        self.ln(h)


def build_pdf():
    pdf = DocPDF()
    pdf.set_title("Advanced Langflow Web Agent -- Technical Documentation")
    pdf.set_author("Claude Code -- Technical Analysis")

    for item in CONTENT:
        kind = item[0]
        if kind == "title":
            pass  # handled with subtitle together
        elif kind == "subtitle":
            # find the title above
            title_text = [x[1] for x in CONTENT if x[0] == "title"][0]
            pdf.add_title_page(title_text, item[1])
        elif kind == "section":
            pdf.add_section(item[1])
        elif kind == "heading2":
            pdf.add_heading2(item[1])
        elif kind == "body":
            pdf.add_body(item[1])
        elif kind == "bullet":
            pdf.add_bullet(item[1])
        elif kind == "code":
            pdf.add_code(item[1])
        elif kind == "spacer":
            pdf.add_spacer(item[1])

    pdf.output(OUTPUT)
    print(f"PDF saved: {OUTPUT}  ({pdf.page_no()} pages)")


if __name__ == "__main__":
    build_pdf()
