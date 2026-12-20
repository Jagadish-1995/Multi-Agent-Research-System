"""
Multi-Agent Research Desk - Streamlit UI (v3)

Run with:  streamlit run app.py
Requires:  streamlit >= 1.39  (container keys are used for styling)
"""

import html as html_lib
import os
import re
import sys
import threading
import time
from datetime import datetime
from urllib.parse import urlparse

import streamlit as st

# ---------------------------------------------------------
# Load Streamlit Cloud Secrets BEFORE importing pipeline
# ---------------------------------------------------------
try:
    for secret_name, secret_value in st.secrets.items():
        if isinstance(secret_value, (str, int, float, bool)):
            os.environ.setdefault(secret_name, str(secret_value))
except Exception:
    # Locally, .env will be loaded by llm_factory.py
    pass

from pipeline import run_research_pipeline  # noqa: E402

# ---------------------------------------------------------
# Settings
# ---------------------------------------------------------
MAX_RUNS_PER_SESSION = 5  # protects your API quota once the app is public

st.set_page_config(
    page_title="Research Desk | Multi-Agent AI",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

AGENTS = [
    {"key": "search", "name": "Search Agent", "role": "Searches the web with Tavily for recent sources"},
    {"key": "reader", "name": "Reader Agent", "role": "Selects the best source and scrapes it in depth"},
    {"key": "writer", "name": "Writer Agent", "role": "Drafts a structured research report"},
    {"key": "critic", "name": "Critic Agent", "role": "Reviews the report and scores its quality"},
]
STEP_KEYS = {1: "search", 2: "reader", 3: "writer", 4: "critic"}
AGENT_LABEL = {a["key"]: a["name"].split()[0].lower() for a in AGENTS}

EXAMPLES = [
    "How did global stock markets respond and recover during the COVID-19 pandemic?",
    "Impact of generative AI on Indian IT services",
    "State of solid-state batteries and when they could reach consumers",
    "How retrieval-augmented generation is changing enterprise search",
]

# ---------------------------------------------------------
# Styling
# ---------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --ink: #0b101d; --ink-2: #121a2c; --ink-3: #1a2440; --line: #273355;
  --text: #e8ecf6; --muted: #8d99b8;
  --blue: #6b93ff; --amber: #ffb454; --green: #5fd4a0; --rose: #ff7b8a;
  --paper: #f6f3ec; --paper-ink: #1c1b19;
}
html, body, [class*="css"], .stApp { font-family: 'Space Grotesk', sans-serif; }
.stApp {
  background:
    radial-gradient(1100px 480px at 88% -8%, rgba(107,147,255,0.16), transparent 60%),
    radial-gradient(800px 380px at -8% 8%, rgba(255,180,84,0.08), transparent 60%),
    linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px) 0 0 / 100% 44px,
    linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px) 0 0 / 44px 100%,
    var(--ink);
  color: var(--text);
}
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 1180px; }

/* Sidebar */
section[data-testid="stSidebar"] { background: var(--ink-2); border-right: 1px solid var(--line); }
section[data-testid="stSidebar"] * { color: var(--text); }
section[data-testid="stSidebar"] .stButton > button {
  width: 100%; text-align: left; background: var(--ink-3); border: 1px solid var(--line);
  color: var(--text); border-radius: 8px; padding: 0.5rem 0.8rem; font-size: 0.84rem;
  line-height: 1.3; justify-content: flex-start;
}
section[data-testid="stSidebar"] .stButton > button:hover { border-color: var(--blue); color: var(--blue); }
.side-note { color: var(--muted); font-size: 0.84rem; line-height: 1.55; }

/* Hero */
.brand { display: inline-flex; align-items: center; gap: 0.6rem; font-size: 0.9rem; color: var(--muted); margin-bottom: 1rem; }
.brand .pip { width: 9px; height: 9px; border-radius: 50%; background: var(--green); animation: ping 2.2s infinite; }
@keyframes ping {
  0% { box-shadow: 0 0 0 0 rgba(95,212,160,0.55); }
  70% { box-shadow: 0 0 0 10px rgba(95,212,160,0); }
  100% { box-shadow: 0 0 0 0 rgba(95,212,160,0); }
}
.hero-title {
  font-family: 'Newsreader', serif; font-weight: 500; font-size: clamp(2.4rem, 5vw, 4rem);
  line-height: 1.03; letter-spacing: -0.025em; margin: 0 0 0.7rem 0; color: var(--text);
}
.hero-title em { font-style: italic; color: var(--amber); }
.hero-sub { color: var(--muted); font-size: 1.05rem; max-width: 650px; margin-bottom: 1.4rem; }

/* Ticker */
.ticker { overflow: hidden; white-space: nowrap; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 0.55rem 0; margin: 0 0 1.5rem 0; }
.ticker-track { display: inline-block; animation: slide 32s linear infinite; color: var(--muted); font-size: 0.82rem; font-family: 'JetBrains Mono', monospace; }
.ticker-track span { margin: 0 1.6rem; }
.ticker-track span::before { content: "/"; color: var(--amber); margin-right: 1.6rem; }
@keyframes slide { from { transform: translateX(0); } to { transform: translateX(-50%); } }

/* Input */
div[data-testid="stTextArea"] textarea {
  background: var(--ink-2); border: 1px solid var(--line); border-radius: 12px; color: var(--text);
  font-size: 1.08rem; padding: 0.95rem 1.1rem;
}
div[data-testid="stTextArea"] textarea:focus { border-color: var(--blue); box-shadow: 0 0 0 3px rgba(107,147,255,0.2); }
div[data-testid="stTextArea"] label { color: var(--muted); }

/* Buttons */
.stButton > button[kind="primary"] {
  background: var(--blue); color: #0a1020; border: none; border-radius: 12px; font-weight: 600;
  padding: 0.75rem 1.6rem; transition: transform .15s ease, box-shadow .15s ease;
}
.stButton > button[kind="primary"]:hover { transform: translateY(-1px); box-shadow: 0 8px 26px rgba(107,147,255,0.4); color: #0a1020; }
.stButton > button[kind="primary"]:disabled { background: var(--ink-3); color: var(--muted); }
.st-key-examples .stButton > button {
  width: 100%; text-align: left; justify-content: flex-start; background: transparent; border: 1px solid var(--line);
  color: var(--muted); border-radius: 10px; padding: 0.7rem 0.9rem; font-size: 0.86rem; line-height: 1.3; min-height: 3.4rem;
}
.st-key-examples .stButton > button:hover { border-color: var(--amber); color: var(--text); }
.stDownloadButton > button { background: var(--ink-3); border: 1px solid var(--line); color: var(--text); border-radius: 10px; }
.stDownloadButton > button:hover { border-color: var(--blue); color: var(--blue); }
.runs-left { color: var(--muted); font-size: 0.82rem; padding-top: 0.9rem; }

/* Relay */
.relay { display: grid; grid-template-columns: repeat(4, 1fr); margin: 1.6rem 0 0.6rem 0; }
.node { position: relative; padding-right: 0.6rem; }
.node::before { content: ""; position: absolute; top: 13px; left: 28px; right: -4px; height: 2px; background: var(--line); }
.node:last-child::before { display: none; }
.node.done::before { background: var(--green); }
.node.active::before { background: linear-gradient(90deg, var(--blue), var(--line), var(--blue)); background-size: 200% 100%; animation: flow 1.2s linear infinite; }
@keyframes flow { from { background-position: 200% 0; } to { background-position: 0 0; } }
.dot {
  position: relative; z-index: 2; width: 28px; height: 28px; border-radius: 50%; background: var(--ink);
  border: 2px solid var(--line); display: flex; align-items: center; justify-content: center;
  font-size: 0.75rem; font-weight: 600; color: var(--muted);
}
.node.active .dot { border-color: var(--blue); color: var(--blue); animation: pulse 1.4s ease-in-out infinite; }
.node.done .dot { border-color: var(--green); background: var(--green); color: #08140e; }
.node-name { margin-top: 0.7rem; font-weight: 600; font-size: 0.95rem; color: var(--text); }
.node.idle .node-name { color: var(--muted); }
.node-role { font-size: 0.8rem; color: var(--muted); margin-top: 0.15rem; max-width: 220px; }
.node-time { font-size: 0.78rem; color: var(--green); margin-top: 0.3rem; min-height: 1rem; font-family: 'JetBrains Mono', monospace; }
@keyframes pulse {
  0% { box-shadow: 0 0 0 0 rgba(107,147,255,0.55); }
  70% { box-shadow: 0 0 0 12px rgba(107,147,255,0); }
  100% { box-shadow: 0 0 0 0 rgba(107,147,255,0); }
}
.bar { height: 3px; background: var(--ink-3); border-radius: 2px; overflow: hidden; margin: 0.4rem 0 1.2rem 0; }
.bar > div { height: 100%; background: linear-gradient(90deg, var(--blue), var(--green)); transition: width .5s ease; }
@media (prefers-reduced-motion: reduce) {
  .node.active .dot, .node.active::before, .brand .pip, .ticker-track { animation: none; }
}
@media (max-width: 700px) {
  .relay { grid-template-columns: 1fr 1fr; row-gap: 1.4rem; }
  .node::before { display: none; }
}

/* Console */
.term {
  background: #070b14; border: 1px solid var(--line); border-radius: 10px; padding: 0.9rem 1.1rem;
  font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; line-height: 1.65; color: #b9c4e0;
  max-height: 380px; overflow-y: auto;
}
.term .ln { display: flex; gap: 0.8rem; }
.term .ag { min-width: 58px; font-weight: 500; }
.ag-search { color: var(--blue); } .ag-reader { color: var(--amber); }
.ag-writer { color: var(--green); } .ag-critic { color: var(--rose); }
.term .tx { word-break: break-word; }
.term .cur { display: inline-block; width: 7px; height: 14px; background: var(--blue); vertical-align: -2px; animation: blink 1s steps(2) infinite; }
@keyframes blink { 50% { opacity: 0; } }
.term-title { font-size: 0.85rem; color: var(--muted); margin: 0.6rem 0 0.4rem 0; }

/* Stats */
.stats {
  display: flex; gap: 2.4rem; flex-wrap: wrap; align-items: center; border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line); padding: 1rem 0; margin: 0.6rem 0 1.4rem 0;
}
.stat-val { font-family: 'Newsreader', serif; font-size: 1.8rem; color: var(--text); line-height: 1; }
.stat-lbl { font-size: 0.8rem; color: var(--muted); margin-top: 0.3rem; }
.ring { position: relative; width: 74px; height: 74px; margin-left: auto; }
.ring svg { transform: rotate(-90deg); }
.ring .rv { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-family: 'Newsreader', serif; font-size: 1.35rem; color: var(--text); }

/* Tabs */
button[data-baseweb="tab"] { color: var(--muted); font-weight: 500; }
button[data-baseweb="tab"][aria-selected="true"] { color: var(--text); }
div[data-baseweb="tab-highlight"] { background-color: var(--blue) !important; }

/* Report sheet */
.st-key-report_sheet {
  background: var(--paper); color: var(--paper-ink); border-radius: 4px; padding: 2.6rem 3.2rem;
  box-shadow: 0 30px 60px -20px rgba(0,0,0,0.6); border-left: 6px solid var(--amber);
}
.st-key-report_sheet * { color: var(--paper-ink); }
.st-key-report_sheet h1, .st-key-report_sheet h2, .st-key-report_sheet h3 { font-family: 'Newsreader', serif; font-weight: 600; letter-spacing: -0.01em; }
.st-key-report_sheet p, .st-key-report_sheet li { font-family: 'Newsreader', serif; font-size: 1.12rem; line-height: 1.72; }
.st-key-report_sheet a { color: #1c4fd1; }
.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0.2rem 0 1.2rem 0; }
.chip { border: 1px solid var(--line); border-radius: 999px; padding: 0.25rem 0.8rem; font-size: 0.8rem; color: var(--muted); }

/* Critic */
.st-key-critic_panel { background: var(--ink-2); border: 1px solid var(--line); border-left: 6px solid var(--rose); border-radius: 4px; padding: 1.8rem 2.1rem; }
.st-key-critic_panel p, .st-key-critic_panel li { line-height: 1.65; color: var(--text); }

/* Sources */
.src-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 0.8rem; margin-bottom: 1rem; }
.src { display: flex; gap: 0.8rem; align-items: center; text-decoration: none; background: var(--ink-2); border: 1px solid var(--line); border-radius: 10px; padding: 0.8rem 1rem; transition: border-color .15s ease; }
.src:hover { border-color: var(--blue); }
.src img { width: 28px; height: 28px; border-radius: 6px; background: var(--ink-3); }
.src .dm { color: var(--text); font-weight: 500; font-size: 0.92rem; }
.src .pt { color: var(--muted); font-size: 0.76rem; word-break: break-all; }
.src .tag { margin-left: auto; font-size: 0.72rem; color: var(--amber); border: 1px solid var(--amber); border-radius: 999px; padding: 0.1rem 0.5rem; white-space: nowrap; }

div[data-testid="stExpander"] { background: var(--ink-2); border: 1px solid var(--line); border-radius: 8px; }
.empty { border: 1px dashed var(--line); border-radius: 10px; padding: 1.3rem 1.6rem; color: var(--muted); max-width: 660px; margin-top: 0.4rem; }
.empty b { color: var(--text); }
.foot { color: var(--muted); font-size: 0.8rem; margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid var(--line); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------
# Live progress: read the "Step - N" prints from pipeline.py
# ---------------------------------------------------------
class _StdoutRouter:
    """Forwards prints to the terminal and, for the thread that registered, to a UI handler."""

    def __init__(self, original):
        self._orig = original
        self.handlers = {}

    def write(self, s):
        handler = self.handlers.get(threading.get_ident())
        if handler is not None:
            try:
                handler(s)
            except Exception:
                pass
        return self._orig.write(s)

    def flush(self):
        return self._orig.flush()

    def __getattr__(self, name):
        return getattr(self._orig, name)


@st.cache_resource
def get_router() -> _StdoutRouter:
    router = _StdoutRouter(sys.stdout)
    sys.stdout = router
    return router


def render_relay(statuses: dict, timings: dict) -> str:
    nodes, done = [], 0
    for i, agent in enumerate(AGENTS, start=1):
        status = statuses.get(agent["key"], "idle")
        if status == "done":
            done += 1
        mark = "&#10003;" if status == "done" else str(i)
        t = timings.get(agent["key"])
        time_txt = f"{t:.1f}s" if t is not None else ""
        nodes.append(
            f'<div class="node {status}"><div class="dot">{mark}</div>'
            f'<div class="node-name">{agent["name"]}</div>'
            f'<div class="node-role">{agent["role"]}</div>'
            f'<div class="node-time">{time_txt}</div></div>'
        )
    active = sum(1 for s in statuses.values() if s == "active")
    pct = int((done + 0.5 * active) / len(AGENTS) * 100)
    return f'<div class="relay">{"".join(nodes)}</div><div class="bar"><div style="width:{pct}%"></div></div>'


def render_console(lines, live=True) -> str:
    rows = lines[-12:] if live else lines
    out = []
    for ln in rows:
        out.append(
            f'<div class="ln"><span class="ag ag-{ln["agent"]}">{ln["agent"]}</span>'
            f'<span class="tx">{html_lib.escape(ln["text"])}</span></div>'
        )
    cursor = '<div class="ln"><span class="cur"></span></div>' if live else ""
    return f'<div class="term">{"".join(out)}{cursor}</div>'


class RunTracker:
    """Turns pipeline prints into relay statuses, timings and console lines."""

    def __init__(self, relay_slot, console_slot):
        self.relay_slot, self.console_slot = relay_slot, console_slot
        self.statuses, self.timings, self.lines = {}, {}, []
        self.current, self.t0, self.buf, self.last_paint = None, None, "", 0.0
        self.begin("search")

    def begin(self, key):
        if self.current == key:
            return  # already running (e.g. the Step - 1 print right after start)
        now = time.time()
        if self.current and self.current != key:
            self.statuses[self.current] = "done"
            self.timings[self.current] = now - self.t0
        self.current, self.t0 = key, now
        self.statuses[key] = "active"
        self.lines.append({"agent": AGENT_LABEL[key], "text": f"{AGENTS[list(AGENT_LABEL).index(key)]['name']} started"})
        self.paint(force=True)

    def feed(self, text: str):
        self.buf += text
        *complete, self.buf = self.buf.split("\n")
        for raw in complete:
            line = raw.strip()
            if not line or set(line) <= {"=", "-", " "}:
                continue
            m = re.search(r"Step\s*-\s*(\d)", line)
            if m and int(m.group(1)) in STEP_KEYS:
                self.begin(STEP_KEYS[int(m.group(1))])
                continue
            snippet = line if len(line) <= 130 else line[:127] + "..."
            self.lines.append({"agent": AGENT_LABEL[self.current], "text": snippet})
        self.paint()

    def finish(self):
        if self.current:
            self.statuses[self.current] = "done"
            self.timings[self.current] = time.time() - self.t0
        for a in AGENTS:
            self.statuses[a["key"]] = "done"
        self.lines.append({"agent": "critic", "text": "pipeline complete"})
        self.paint(force=True)

    def paint(self, force=False):
        now = time.time()
        if not force and now - self.last_paint < 0.25:
            return
        self.last_paint = now
        self.relay_slot.markdown(render_relay(self.statuses, self.timings), unsafe_allow_html=True)
        self.console_slot.markdown(render_console(self.lines, live=True), unsafe_allow_html=True)


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------
def as_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if hasattr(value, "content"):
        return as_text(value.content)
    if isinstance(value, list):
        return "\n".join(
            (b.get("text", "") if isinstance(b, dict) else str(b)) for b in value
        )
    return str(value)


def extract_score(text: str):
    for pat in (r"(\d+(?:\.\d+)?)\s*/\s*10", r"(\d+(?:\.\d+)?)\s*out of\s*10"):
        m = re.search(pat, text)
        if m:
            val = float(m.group(1))
            if 0 <= val <= 10:
                return val
    return None


def score_ring(score: float) -> str:
    r = 32
    c = 2 * 3.14159 * r
    color = "#5fd4a0" if score >= 7.5 else "#ffb454" if score >= 5 else "#ff7b8a"
    offset = c * (1 - score / 10)
    return (
        '<div class="ring"><svg width="74" height="74" viewBox="0 0 74 74">'
        f'<circle cx="37" cy="37" r="{r}" fill="none" stroke="#1a2440" stroke-width="6"/>'
        f'<circle cx="37" cy="37" r="{r}" fill="none" stroke="{color}" stroke-width="6" '
        f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{offset:.1f}"/></svg>'
        f'<div class="rv">{score:g}</div></div>'
    )


def extract_urls(text: str):
    urls = re.findall(r"https?://[^\s\)\]\>\"'\}]+", text)
    seen, unique = set(), []
    for u in urls:
        u = u.rstrip(".,;")
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def extract_headings(md: str):
    return [re.sub(r"[#*`]", "", h).strip() for h in re.findall(r"^#{1,3}\s+(.+)$", md, flags=re.M)][:10]


def sources_html(search_text: str, scraped_text: str) -> str:
    scraped_urls = set(extract_urls(scraped_text))
    cards = []
    for u in extract_urls(search_text + "\n" + scraped_text):
        parsed = urlparse(u)
        domain = parsed.netloc.replace("www.", "")
        if not domain:
            continue
        path = parsed.path if len(parsed.path) > 1 else ""
        tag = '<span class="tag">read in depth</span>' if u in scraped_urls else ""
        cards.append(
            f'<a class="src" href="{html_lib.escape(u, quote=True)}" target="_blank" rel="noopener noreferrer">'
            f'<img src="https://www.google.com/s2/favicons?domain={html_lib.escape(domain)}&sz=64" alt="">'
            f'<div><div class="dm">{html_lib.escape(domain)}</div>'
            f'<div class="pt">{html_lib.escape(path[:60])}</div></div>{tag}</a>'
        )
    return f'<div class="src-grid">{"".join(cards)}</div>' if cards else ""


def make_download_text(topic, result) -> str:
    return "\n".join([
        f"# Research Report: {topic}", "",
        "## Final Report", as_text(result.get("report")), "",
        "## Critic Feedback", as_text(result.get("feedback")), "",
        "## Search Results", as_text(result.get("search_results")), "",
        "## Scraped Content", as_text(result.get("scraped_content")),
    ])


def report_as_html(topic: str, report_md: str) -> str:
    try:
        import markdown  # optional dependency
        body = markdown.markdown(report_md, extensions=["tables", "fenced_code"])
    except Exception:
        body = f"<pre style='white-space:pre-wrap'>{html_lib.escape(report_md)}</pre>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html_lib.escape(topic)}</title>"
        "<style>body{max-width:760px;margin:3rem auto;padding:0 1.2rem;font-family:Georgia,serif;"
        "line-height:1.7;color:#1c1b19;background:#f6f3ec}h1,h2,h3{line-height:1.2}a{color:#1c4fd1}"
        "table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:.4rem .7rem}</style></head>"
        f"<body>{body}</body></html>"
    )


def set_topic(value: str):
    st.session_state["topic_input"] = value


# ---------------------------------------------------------
# Session state
# ---------------------------------------------------------
st.session_state.setdefault("latest_result", None)
st.session_state.setdefault("research_history", [])
st.session_state.setdefault("topic_input", "")
st.session_state.setdefault("run_count", 0)

runs_left = MAX_RUNS_PER_SESSION - st.session_state.run_count

# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### Research Desk")
    st.caption("A multi-agent research workflow")
    st.markdown("---")
    st.markdown("**Agent workflow**")
    st.markdown(
        '<div class="side-note">1. Search Agent searches the web using Tavily.<br>'
        "2. Reader Agent selects and scrapes useful sources.<br>"
        "3. Writer generates a structured research report.<br>"
        "4. Critic evaluates the generated report.</div>",
        unsafe_allow_html=True,
    )
    st.markdown("---")
    st.markdown("**Automatic model fallback**")
    st.markdown(
        '<div class="side-note">If a Groq model hits a rate limit or is unavailable, the system '
        "switches to another configured model so the workflow can continue.</div>",
        unsafe_allow_html=True,
    )
    if st.session_state.research_history:
        st.markdown("---")
        st.markdown("**Recent research**")
        history = st.session_state.research_history
        for i in range(len(history) - 1, max(len(history) - 6, -1), -1):
            item = history[i]
            if st.button(item["topic"][:46], key=f"hist_{i}"):
                st.session_state.latest_result = item["result"]
                st.session_state.latest_topic = item["topic"]
    st.markdown("---")
    st.markdown(
        '<div class="side-note">Built with Python, Streamlit, LangChain, LangGraph, '
        "Groq, Tavily and BeautifulSoup.</div>",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------
# Hero
# ---------------------------------------------------------
stack = ["Python", "Streamlit", "LangChain", "LangGraph", "Groq", "Tavily", "BeautifulSoup", "Multi-agent", "RAG-style research"]
ticker_items = "".join(f"<span>{s}</span>" for s in stack)

st.markdown(
    '<div class="brand"><span class="pip"></span>Research Desk, multi-agent system</div>'
    '<h1 class="hero-title">Four agents. One question. <em>A reviewed report.</em></h1>'
    '<div class="hero-sub">Give the desk a topic. It searches the web, reads the best source, '
    "writes a structured report, and then argues with itself about what is missing.</div>"
    f'<div class="ticker"><div class="ticker-track">{ticker_items}{ticker_items}</div></div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# Input
# ---------------------------------------------------------
topic = st.text_area(
    "What would you like to research?",
    key="topic_input",
    height=100,
    placeholder="Example: How did global stock markets respond and recover during the COVID-19 pandemic?",
    help="Specific questions usually produce more useful research.",
)

c1, c2 = st.columns([1, 3])
submitted = c1.button("Start research", type="primary", disabled=runs_left <= 0)
c2.markdown(
    f'<div class="runs-left">{max(runs_left, 0)} of {MAX_RUNS_PER_SESSION} runs left in this session</div>',
    unsafe_allow_html=True,
)

with st.container(key="examples"):
    cols = st.columns(2)
    for i, ex in enumerate(EXAMPLES):
        cols[i % 2].button(ex, key=f"ex_{i}", on_click=set_topic, args=(ex,))

relay_slot = st.empty()
console_slot = st.empty()

# ---------------------------------------------------------
# Run
# ---------------------------------------------------------
if submitted:
    cleaned = topic.strip()
    if not cleaned:
        st.warning("Please enter a research topic before starting.")
    else:
        router = get_router()
        tracker = RunTracker(relay_slot, console_slot)
        tid = threading.get_ident()
        router.handlers[tid] = tracker.feed
        try:
            result = run_research_pipeline(cleaned)
            tracker.finish()
            result = dict(result)
            result["timings"] = dict(tracker.timings)
            result["log"] = list(tracker.lines)
            st.session_state.latest_result = result
            st.session_state.latest_topic = cleaned
            st.session_state.run_count += 1
            st.session_state.research_history.append(
                {"topic": cleaned, "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "result": result}
            )
            console_slot.empty()
        except Exception as exc:
            console_slot.empty()
            st.error("The research pipeline could not be completed.")
            msg = str(exc).lower()
            if any(k in msg for k in ["rate limit", "rate_limit_exceeded", "tokens per minute", "quota", "all configured models"]):
                st.warning(
                    "The configured Groq models may have exhausted their available quotas. "
                    "Please wait for quota recovery and try again."
                )
            else:
                st.info("Please check your API keys, internet connection, package configuration and application logs.")
            with st.expander("Technical error details"):
                st.exception(exc)
        finally:
            router.handlers.pop(tid, None)

# ---------------------------------------------------------
# Results
# ---------------------------------------------------------
result = st.session_state.latest_result

if result:
    report = as_text(result.get("report"))
    feedback = as_text(result.get("feedback"))
    search_text = as_text(result.get("search_results"))
    scraped_text = as_text(result.get("scraped_content"))
    shown_topic = st.session_state.get("latest_topic", "")

    relay_slot.markdown(
        render_relay({a["key"]: "done" for a in AGENTS}, result.get("timings", {})),
        unsafe_allow_html=True,
    )

    total_time = sum(result.get("timings", {}).values())
    words = len(report.split())
    read_min = max(1, round(words / 220))
    src_count = len(extract_urls(search_text + "\n" + scraped_text))
    score = extract_score(feedback)

    stats = (
        '<div class="stats">'
        f'<div><div class="stat-val">{total_time:.0f}s</div><div class="stat-lbl">total run time</div></div>'
        f'<div><div class="stat-val">{words:,}</div><div class="stat-lbl">words, about {read_min} min read</div></div>'
        f'<div><div class="stat-val">{src_count}</div><div class="stat-lbl">sources found</div></div>'
        + (score_ring(score) if score is not None else "")
        + "</div>"
    )
    st.markdown(stats, unsafe_allow_html=True)
    st.caption(f"Topic: {shown_topic}")

    tab_report, tab_critic, tab_sources, tab_log = st.tabs(
        ["Final report", "Critic feedback", "Sources", "Agent activity"]
    )

    with tab_report:
        heads = extract_headings(report)
        if heads:
            chips = "".join(f'<span class="chip">{html_lib.escape(h)}</span>' for h in heads)
            st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)
        if report:
            with st.container(key="report_sheet"):
                st.markdown(report)
        else:
            st.info("This stage did not return any content.")
        d1, d2, _ = st.columns([1.3, 1.3, 3])
        d1.download_button(
            "Download full Markdown", data=make_download_text(shown_topic, result),
            file_name="research_report.md", mime="text/markdown",
        )
        d2.download_button(
            "Download report HTML", data=report_as_html(shown_topic, report),
            file_name="research_report.html", mime="text/html",
        )

    with tab_critic:
        with st.container(key="critic_panel"):
            if score is not None:
                st.markdown(f"**Quality score: {score:g} out of 10**")
            if feedback:
                st.markdown(feedback)
            else:
                st.info("This stage did not return any content.")

    with tab_sources:
        cards = sources_html(search_text, scraped_text)
        if cards:
            st.markdown(cards, unsafe_allow_html=True)
        else:
            st.caption("No links were found in the agent outputs.")
        with st.expander("Search Agent raw output"):
            st.markdown(search_text or "No output.")
        with st.expander("Reader Agent raw output (scraped content)"):
            st.markdown(scraped_text or "No output.")

    with tab_log:
        st.markdown('<div class="term-title">What the agents printed while working.</div>', unsafe_allow_html=True)
        st.markdown(render_console(result.get("log", []), live=False), unsafe_allow_html=True)

elif not submitted:
    relay_slot.markdown(render_relay({}, {}), unsafe_allow_html=True)
    st.markdown(
        '<div class="empty"><b>No report yet.</b><br>Enter a topic or pick one above, then select '
        "Start research. You will see each agent work in real time, and a full run can take a few minutes.</div>",
        unsafe_allow_html=True,
    )

st.markdown(
    '<div class="foot">Built with Streamlit, LangChain, LangGraph, Groq, Tavily and BeautifulSoup.</div>',
    unsafe_allow_html=True,
)