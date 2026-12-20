"""
Multi-Agent Research Desk - Streamlit UI (v2)

Run with:  streamlit run app.py
Requires:  streamlit >= 1.39  (uses container keys for styling)
"""

import html as html_lib
import json
import re
import time
from urllib.parse import urlparse

import streamlit as st

from agents import build_search_agent, build_reader_agent, writer_chain, critic_chain

# ----------------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Research Desk | Multi-Agent AI",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

AGENTS = [
    {"key": "search", "name": "Search Agent", "role": "Scans the web for recent, reliable sources"},
    {"key": "reader", "name": "Reader Agent", "role": "Picks the best source and scrapes it in depth"},
    {"key": "writer", "name": "Writer Agent", "role": "Drafts a structured research report"},
    {"key": "critic", "name": "Critic Agent", "role": "Reviews the report and scores its quality"},
]
AGENT_LABEL = {a["key"]: a["name"].split()[0].lower() for a in AGENTS}

EXAMPLES = [
    "Impact of generative AI on Indian IT services",
    "State of solid-state batteries in 2026",
    "How retrieval-augmented generation is changing enterprise search",
    "Quantum computing progress and realistic timelines",
]

# ----------------------------------------------------------------------------
# Styling
# ----------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --ink: #0b101d;
  --ink-2: #121a2c;
  --ink-3: #1a2440;
  --line: #273355;
  --text: #e8ecf6;
  --muted: #8d99b8;
  --blue: #6b93ff;
  --amber: #ffb454;
  --green: #5fd4a0;
  --rose: #ff7b8a;
  --paper: #f6f3ec;
  --paper-ink: #1c1b19;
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

/* Hero */
.brand {
  display: inline-flex; align-items: center; gap: 0.6rem;
  font-size: 0.9rem; color: var(--muted); margin-bottom: 1rem;
}
.brand .pip {
  width: 9px; height: 9px; border-radius: 50%; background: var(--green);
  box-shadow: 0 0 0 0 rgba(95,212,160,0.6); animation: ping 2.2s infinite;
}
@keyframes ping {
  0% { box-shadow: 0 0 0 0 rgba(95,212,160,0.55); }
  70% { box-shadow: 0 0 0 10px rgba(95,212,160,0); }
  100% { box-shadow: 0 0 0 0 rgba(95,212,160,0); }
}
.hero-title {
  font-family: 'Newsreader', serif; font-weight: 500;
  font-size: clamp(2.4rem, 5vw, 4rem); line-height: 1.03; letter-spacing: -0.025em;
  margin: 0 0 0.7rem 0; color: var(--text);
}
.hero-title em { font-style: italic; color: var(--amber); }
.hero-sub { color: var(--muted); font-size: 1.05rem; max-width: 650px; margin-bottom: 1.5rem; }

/* Input */
div[data-testid="stTextInput"] input {
  background: var(--ink-2); border: 1px solid var(--line); border-radius: 12px;
  color: var(--text); font-size: 1.1rem; padding: 0.95rem 1.1rem;
}
div[data-testid="stTextInput"] input:focus {
  border-color: var(--blue); box-shadow: 0 0 0 3px rgba(107,147,255,0.2);
}
div[data-testid="stTextInput"] label { color: var(--muted); }

/* Buttons */
.stButton > button[kind="primary"] {
  background: var(--blue); color: #0a1020; border: none; border-radius: 12px;
  font-weight: 600; padding: 0.75rem 1.6rem; transition: transform .15s ease, box-shadow .15s ease;
}
.stButton > button[kind="primary"]:hover {
  transform: translateY(-1px); box-shadow: 0 8px 26px rgba(107,147,255,0.4); color: #0a1020;
}
.st-key-examples .stButton > button {
  width: 100%; text-align: left; justify-content: flex-start; background: transparent;
  border: 1px solid var(--line); color: var(--muted); border-radius: 10px;
  padding: 0.7rem 0.9rem; font-size: 0.88rem; line-height: 1.3; min-height: 3.2rem;
}
.st-key-examples .stButton > button:hover { border-color: var(--amber); color: var(--text); }
.stDownloadButton > button {
  background: var(--ink-3); border: 1px solid var(--line); color: var(--text); border-radius: 10px;
}
.stDownloadButton > button:hover { border-color: var(--blue); color: var(--blue); }

/* Pipeline relay */
.relay { display: grid; grid-template-columns: repeat(4, 1fr); margin: 1.6rem 0 0.6rem 0; }
.node { position: relative; padding-right: 0.6rem; }
.node::before {
  content: ""; position: absolute; top: 13px; left: 28px; right: -4px; height: 2px; background: var(--line);
}
.node:last-child::before { display: none; }
.node.done::before { background: var(--green); }
.node.active::before {
  background: linear-gradient(90deg, var(--blue), var(--line), var(--blue)); background-size: 200% 100%;
  animation: flow 1.2s linear infinite;
}
@keyframes flow { from { background-position: 200% 0; } to { background-position: 0 0; } }
.dot {
  position: relative; z-index: 2; width: 28px; height: 28px; border-radius: 50%;
  background: var(--ink); border: 2px solid var(--line); display: flex; align-items: center;
  justify-content: center; font-size: 0.75rem; font-weight: 600; color: var(--muted);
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
  .node.active .dot, .node.active::before, .brand .pip { animation: none; }
}
@media (max-width: 700px) {
  .relay { grid-template-columns: 1fr 1fr; row-gap: 1.4rem; }
  .node::before { display: none; }
}

/* Live trace terminal */
.term {
  background: #070b14; border: 1px solid var(--line); border-radius: 10px; padding: 0.9rem 1.1rem;
  font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; line-height: 1.65; color: #b9c4e0;
  max-height: 420px; overflow-y: auto;
}
.term .ln { display: flex; gap: 0.8rem; }
.term .ag { min-width: 58px; font-weight: 500; }
.ag-search { color: var(--blue); } .ag-reader { color: var(--amber); }
.ag-writer { color: var(--green); } .ag-critic { color: var(--rose); }
.term .tx { word-break: break-word; }
.term .cur { display: inline-block; width: 7px; height: 14px; background: var(--blue); vertical-align: -2px; animation: blink 1s steps(2) infinite; }
@keyframes blink { 50% { opacity: 0; } }
.term-title { font-size: 0.85rem; color: var(--muted); margin: 1rem 0 0.4rem 0; }

/* Stats strip */
.stats {
  display: flex; gap: 2.4rem; flex-wrap: wrap; align-items: center;
  border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);
  padding: 1rem 0; margin: 0.6rem 0 1.4rem 0;
}
.stat-val { font-family: 'Newsreader', serif; font-size: 1.8rem; color: var(--text); line-height: 1; }
.stat-lbl { font-size: 0.8rem; color: var(--muted); margin-top: 0.3rem; }
.ring { position: relative; width: 74px; height: 74px; margin-left: auto; }
.ring svg { transform: rotate(-90deg); }
.ring .rv {
  position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  font-family: 'Newsreader', serif; font-size: 1.35rem; color: var(--text);
}

/* Tabs */
button[data-baseweb="tab"] { color: var(--muted); font-weight: 500; }
button[data-baseweb="tab"][aria-selected="true"] { color: var(--text); }
div[data-baseweb="tab-highlight"] { background-color: var(--blue) !important; }

/* Report sheet */
.st-key-report_sheet, .st-key-live_sheet {
  background: var(--paper); color: var(--paper-ink); border-radius: 4px; padding: 2.6rem 3.2rem;
  box-shadow: 0 30px 60px -20px rgba(0,0,0,0.6); border-left: 6px solid var(--amber);
}
.st-key-report_sheet *, .st-key-live_sheet * { color: var(--paper-ink); }
.st-key-report_sheet h1, .st-key-report_sheet h2, .st-key-report_sheet h3,
.st-key-live_sheet h1, .st-key-live_sheet h2, .st-key-live_sheet h3 {
  font-family: 'Newsreader', serif; font-weight: 600; letter-spacing: -0.01em;
}
.st-key-report_sheet p, .st-key-report_sheet li, .st-key-live_sheet p, .st-key-live_sheet li {
  font-family: 'Newsreader', serif; font-size: 1.12rem; line-height: 1.72;
}
.st-key-report_sheet a, .st-key-live_sheet a { color: #1c4fd1; }
.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0.2rem 0 1.2rem 0; }
.chip {
  border: 1px solid var(--line); border-radius: 999px; padding: 0.25rem 0.8rem;
  font-size: 0.8rem; color: var(--muted);
}
.live-note { color: var(--blue); font-size: 0.85rem; margin: 0.2rem 0 0.6rem 0; }

/* Critic panel */
.st-key-critic_panel {
  background: var(--ink-2); border: 1px solid var(--line); border-left: 6px solid var(--rose);
  border-radius: 4px; padding: 1.8rem 2.1rem;
}
.st-key-critic_panel p, .st-key-critic_panel li { line-height: 1.65; color: var(--text); }

/* Source cards */
.src-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 0.8rem; }
.src {
  display: flex; gap: 0.8rem; align-items: center; text-decoration: none; background: var(--ink-2);
  border: 1px solid var(--line); border-radius: 10px; padding: 0.8rem 1rem;
  transition: border-color .15s ease;
}
.src:hover { border-color: var(--blue); }
.src img { width: 28px; height: 28px; border-radius: 6px; background: var(--ink-3); }
.src .dm { color: var(--text); font-weight: 500; font-size: 0.92rem; }
.src .pt { color: var(--muted); font-size: 0.76rem; word-break: break-all; }
.src .tag { margin-left: auto; font-size: 0.72rem; color: var(--amber); border: 1px solid var(--amber); border-radius: 999px; padding: 0.1rem 0.5rem; white-space: nowrap; }

div[data-testid="stExpander"] { background: var(--ink-2); border: 1px solid var(--line); border-radius: 8px; }

.empty {
  border: 1px dashed var(--line); border-radius: 10px; padding: 1.3rem 1.6rem;
  color: var(--muted); max-width: 640px; margin-top: 0.4rem;
}
.empty b { color: var(--text); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def to_text(content) -> str:
    """Normalise LangChain outputs (str, message, or list of content blocks) to plain text."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            parts.append(block.get("text", "") if isinstance(block, dict) else str(block))
        return "\n".join(p for p in parts if p)
    if hasattr(content, "content"):
        return to_text(content.content)
    return str(content)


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


def render_trace(events, live=True) -> str:
    rows = events[-14:] if live else events
    lines = []
    for ev in rows:
        lines.append(
            f'<div class="ln"><span class="ag ag-{ev["agent"]}">{ev["agent"]}</span>'
            f'<span class="tx">{html_lib.escape(ev["text"])}</span></div>'
        )
    cursor = '<div class="ln"><span class="cur"></span></div>' if live else ""
    return f'<div class="term">{"".join(lines)}{cursor}</div>'


def extract_score(text: str):
    for pat in (r"(\d+(?:\.\d+)?)\s*/\s*10", r"(\d+(?:\.\d+)?)\s*out of\s*10"):
        m = re.search(pat, text)
        if m:
            val = float(m.group(1))
            if 0 <= val <= 10:
                return val
    return None


def score_ring(score: float) -> str:
    r, c = 32, 2 * 3.14159 * 32
    color = "#5fd4a0" if score >= 7.5 else "#ffb454" if score >= 5 else "#ff7b8a"
    offset = c * (1 - score / 10)
    shown = f"{score:g}"
    return (
        '<div class="ring"><svg width="74" height="74" viewBox="0 0 74 74">'
        f'<circle cx="37" cy="37" r="{r}" fill="none" stroke="#1a2440" stroke-width="6"/>'
        f'<circle cx="37" cy="37" r="{r}" fill="none" stroke="{color}" stroke-width="6" '
        f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{offset:.1f}"/></svg>'
        f'<div class="rv">{shown}</div></div>'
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
        safe_u = html_lib.escape(u, quote=True)
        cards.append(
            f'<a class="src" href="{safe_u}" target="_blank" rel="noopener noreferrer">'
            f'<img src="https://www.google.com/s2/favicons?domain={html_lib.escape(domain)}&sz=64" alt="">'
            f'<div><div class="dm">{html_lib.escape(domain)}</div>'
            f'<div class="pt">{html_lib.escape(path[:60])}</div></div>{tag}</a>'
        )
    return f'<div class="src-grid">{"".join(cards)}</div>' if cards else ""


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


def short(text: str, n: int = 110) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 3] + "..."


def stream_agent(agent, prompt: str, agent_key: str, events: list, on_event):
    """Run a LangGraph agent and emit tool-call events as they happen. Returns final text."""
    label = AGENT_LABEL[agent_key]
    payload = {"messages": [("user", prompt)]}
    seen, final = 0, ""
    try:
        for chunk in agent.stream(payload, stream_mode="values"):
            msgs = chunk.get("messages", [])
            for msg in msgs[seen:]:
                mtype = getattr(msg, "type", "")
                if mtype == "ai":
                    for call in getattr(msg, "tool_calls", None) or []:
                        args = short(json.dumps(call.get("args", {}), ensure_ascii=False), 90)
                        events.append({"agent": label, "text": f"calling {call.get('name')}  {args}"})
                    text = to_text(msg.content)
                    if text:
                        final = text
                elif mtype == "tool":
                    name = getattr(msg, "name", "tool")
                    body = to_text(msg.content)
                    events.append({"agent": label, "text": f"{name} returned {len(body):,} characters"})
                on_event()
            seen = len(msgs)
    except AttributeError:
        # Agent object without .stream(): fall back to a single invoke
        res = agent.invoke(payload)
        final = to_text(res["messages"][-1].content)
        events.append({"agent": label, "text": "finished"})
        on_event()
    return final


def run_pipeline_with_ui(topic: str, relay_slot, trace_slot, sheet_slot) -> dict:
    """Same four steps as pipeline.py, with live progress, trace and streaming report."""
    statuses, timings, events, state = {}, {}, [], {}

    def refresh():
        relay_slot.markdown(render_relay(statuses, timings), unsafe_allow_html=True)
        trace_slot.markdown(render_trace(events, live=True), unsafe_allow_html=True)

    def start(key, note):
        statuses[key] = "active"
        events.append({"agent": AGENT_LABEL[key], "text": note})
        refresh()
        return time.time()

    def finish(key, t0):
        statuses[key] = "done"
        timings[key] = time.time() - t0
        refresh()

    refresh()

    # 1. Search
    t0 = start("search", f"starting search for: {topic}")
    state["search_results"] = stream_agent(
        build_search_agent(),
        f"Find recent, reliable and detailed information about {topic}",
        "search", events, refresh,
    )
    finish("search", t0)

    # 2. Read
    t0 = start("reader", "selecting the most relevant source")
    state["scraped_content"] = stream_agent(
        build_reader_agent(),
        f"Based on the following search result about {topic}, "
        f"pick the most relevant URL and scrape it for deeper content.\n\n"
        f"Search Results:\n{state['search_results'][:800]}",
        "reader", events, refresh,
    )
    finish("reader", t0)

    # 3. Write (streamed into a paper sheet)
    t0 = start("writer", "drafting report")
    research_combined = (
        f"Search Results : \n\n{state['search_results']}\n\n"
        f"Detailed Scraped Content : \n {state['scraped_content']}"
    )
    inputs = {"topic": topic, "research": research_combined}
    chunks, n = [], 0
    with sheet_slot.container(key="live_sheet"):
        st.markdown('<div class="live-note">Writer Agent is drafting live...</div>', unsafe_allow_html=True)
        live_md = st.empty()
        try:
            for ch in writer_chain.stream(inputs):
                chunks.append(to_text(ch))
                n += 1
                if n % 6 == 0:
                    live_md.markdown("".join(chunks) + " |")
            state["report"] = "".join(chunks)
            if not state["report"].strip():
                raise ValueError("empty stream")
        except Exception:
            state["report"] = to_text(writer_chain.invoke(inputs))
        live_md.markdown(state["report"])
    events.append({"agent": "writer", "text": f"report complete, {len(state['report'].split()):,} words"})
    finish("writer", t0)
    sheet_slot.empty()

    # 4. Critic
    t0 = start("critic", "reviewing the report")
    state["feedback"] = to_text(critic_chain.invoke({"report": state["report"]}))
    events.append({"agent": "critic", "text": "review complete"})
    finish("critic", t0)

    state["timings"] = timings
    state["trace"] = events
    state["topic"] = topic
    return state


# ----------------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------------
st.session_state.setdefault("result", None)
st.session_state.setdefault("history", [])
st.session_state.setdefault("topic_input", "")

# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Research Desk")
    st.caption("A pipeline of four specialised agents. Each one hands its work to the next.")
    st.markdown(
        "**How it works**\n\n"
        "1. Search finds sources\n"
        "2. Reader scrapes the best one\n"
        "3. Writer drafts the report\n"
        "4. Critic scores and critiques it"
    )
    if st.session_state["history"]:
        st.markdown("---")
        st.markdown("**Previous runs**")
        for i in range(len(st.session_state["history"]) - 1, -1, -1):
            item = st.session_state["history"][i]
            if st.button(item["topic"][:48], key=f"hist_{i}"):
                st.session_state["result"] = item
    st.markdown("---")
    st.caption("Built with LangChain, LangGraph and Streamlit.")

# ----------------------------------------------------------------------------
# Hero and input
# ----------------------------------------------------------------------------
st.markdown(
    '<div class="brand"><span class="pip"></span>Research Desk, multi-agent system</div>'
    '<h1 class="hero-title">Four agents. One question. <em>A reviewed report.</em></h1>'
    '<div class="hero-sub">Give the desk a topic. It searches the web, reads the best source, '
    "writes a structured report, and then argues with itself about what is missing.</div>",
    unsafe_allow_html=True,
)

topic = st.text_input(
    "Research topic",
    key="topic_input",
    placeholder="For example: How are Indian startups using LLM agents in 2026?",
)
run = st.button("Start research", type="primary")

with st.container(key="examples"):
    cols = st.columns(2)
    for i, ex in enumerate(EXAMPLES):
        cols[i % 2].button(ex, key=f"ex_{i}", on_click=set_topic, args=(ex,))

relay_slot = st.empty()
trace_slot = st.empty()
sheet_slot = st.empty()

# ----------------------------------------------------------------------------
# Run
# ----------------------------------------------------------------------------
if run:
    if not topic.strip():
        st.warning("Enter a research topic to begin.")
    else:
        try:
            result = run_pipeline_with_ui(topic.strip(), relay_slot, trace_slot, sheet_slot)
            trace_slot.empty()
            st.session_state["result"] = result
            st.session_state["history"].append(result)
        except Exception as e:
            trace_slot.empty()
            sheet_slot.empty()
            st.error(
                f"The pipeline stopped with an error: {e}\n\n"
                "Check the API keys in your .env file and your internet connection, then try again."
            )

# ----------------------------------------------------------------------------
# Results
# ----------------------------------------------------------------------------
result = st.session_state["result"]

if result:
    relay_slot.markdown(
        render_relay({a["key"]: "done" for a in AGENTS}, result.get("timings", {})),
        unsafe_allow_html=True,
    )

    total_time = sum(result.get("timings", {}).values())
    words = len(result["report"].split())
    read_min = max(1, round(words / 220))
    src_count = len(extract_urls(result["search_results"] + "\n" + result["scraped_content"]))
    score = extract_score(result["feedback"])

    stats = (
        '<div class="stats">'
        f'<div><div class="stat-val">{total_time:.0f}s</div><div class="stat-lbl">total run time</div></div>'
        f'<div><div class="stat-val">{words:,}</div><div class="stat-lbl">words, about {read_min} min read</div></div>'
        f'<div><div class="stat-val">{src_count}</div><div class="stat-lbl">sources found</div></div>'
        + (f'{score_ring(score)}' if score is not None else "")
        + "</div>"
    )
    st.markdown(stats, unsafe_allow_html=True)

    tab_report, tab_critic, tab_sources, tab_trace = st.tabs(
        ["Report", "Critic review", "Sources", "Agent activity"]
    )

    with tab_report:
        heads = extract_headings(result["report"])
        if heads:
            chips = "".join(f'<span class="chip">{html_lib.escape(h)}</span>' for h in heads)
            st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)
        with st.container(key="report_sheet"):
            st.markdown(result["report"])
        d1, d2, _ = st.columns([1, 1, 3])
        d1.download_button(
            "Download Markdown", data=result["report"],
            file_name="research_report.md", mime="text/markdown",
        )
        d2.download_button(
            "Download HTML", data=report_as_html(result["topic"], result["report"]),
            file_name="research_report.html", mime="text/html",
        )

    with tab_critic:
        with st.container(key="critic_panel"):
            if score is not None:
                st.markdown(f"**Quality score: {score:g} out of 10**")
            st.markdown(result["feedback"])

    with tab_sources:
        cards = sources_html(result["search_results"], result["scraped_content"])
        if cards:
            st.markdown(cards, unsafe_allow_html=True)
        else:
            st.caption("No links were found in the agent outputs.")
        with st.expander("Search Agent raw output"):
            st.markdown(result["search_results"])
        with st.expander("Reader Agent raw output (scraped content)"):
            st.markdown(result["scraped_content"])

    with tab_trace:
        st.markdown(
            '<div class="term-title">Every tool call the agents made, in order.</div>',
            unsafe_allow_html=True,
        )
        st.markdown(render_trace(result.get("trace", []), live=False), unsafe_allow_html=True)

elif not run:
    relay_slot.markdown(render_relay({}, {}), unsafe_allow_html=True)
    st.markdown(
        '<div class="empty"><b>No report yet.</b><br>Enter a topic or pick one above, then select '
        "Start research. You will see each agent work in real time, and a full run usually takes "
        "a minute or two.</div>",
        unsafe_allow_html=True,
    )
