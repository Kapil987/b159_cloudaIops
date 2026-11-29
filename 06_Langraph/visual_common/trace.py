"""
Shared helpers for the visual guide. Every chapter's app.py uses these.

A notebook shows you code and a final answer. These helpers show what happens in
between, which is where the learning is:

  run_with_trace()   run the graph and record every step: which node, what it changed
  graph_dot()        draw the graph, with the path this run took lit up
  show_state_step()  show one step as a before / after table
  show_message_steps()  the same idea for chat graphs, where the state is a message list
  show_source()      show the chapter's graph.py, so the code is next to the result

You do not need to read this file to follow a chapter. The chapter's graph.py is the lesson.
"""
import copy
import inspect
import json
import os
from types import ModuleType
from typing import Any

import streamlit as st

START_ID, END_ID = "__start__", "__end__"


def llm_or_stop(chapter):
    """The chat model for a chapter that needs one (chapters 3 to 7).

    If GROQ_API_KEY is missing, say so plainly and stop the app, instead of showing a stack trace.
    A test can put a stand-in model in st.session_state["llm"] to skip this.
    """
    if "llm" not in st.session_state:
        if chapter.MODEL.startswith("groq:") and not os.getenv("GROQ_API_KEY"):
            st.error("GROQ_API_KEY is not set. Copy `.env.example` to `.env` in the 06_Langraph folder, "
                     "add your Groq key, and restart this app.")
            st.stop()
        st.session_state["llm"] = chapter.make_llm()
    return st.session_state["llm"]


# ---------------------------------------------------------------------------
# 1. Run a graph and record what happened
# ---------------------------------------------------------------------------

def run_with_trace(graph, input_state: dict, config: dict | None = None) -> dict:
    """Run the graph and record each step.

    Returns {"initial": state before any node, "steps": [...], "final": last state,
             "error": exception or None, "interrupts": [...]}.
    Each step is {"node", "update" (what the node returned), "before", "after" (full state)}.
    `interrupts` holds what a node asked a human (chapter 7). It is empty for every other chapter.

    Under the hood this is graph.stream(). LangGraph sends a "values" chunk (the whole
    state) and an "updates" chunk (which node just ran, and what it returned). We pair them up.
    If a node raises, we keep the steps that did run and hand the error back, so the app can
    show how far the graph got.
    """
    initial = None
    before = None
    pending: list[tuple[str, Any]] = []
    steps: list[dict] = []
    interrupts: list[Any] = []
    error: Exception | None = None
    try:
        for mode, chunk in graph.stream(input_state, config, stream_mode=["updates", "values"]):
            if mode == "updates":
                for node, update in chunk.items():
                    if node == "__interrupt__":  # the graph paused to ask a human: not a node
                        interrupts.extend(update)
                    else:
                        pending.append((node, update))
                continue
            # A "values" chunk. Copy it now: some nodes change their state dict in place.
            snapshot = {k: copy.deepcopy(v) for k, v in chunk.items() if k != "__interrupt__"}
            if initial is None:
                initial = snapshot
            else:
                for node, update in pending:
                    steps.append({"node": node, "update": copy.deepcopy(update), "before": before, "after": snapshot})
                pending = []
            before = snapshot
    except Exception as exc:  # shown by the app, never hidden
        error = exc
        # A node can run fine and the failure come right after it (a bad routing answer, for
        # example). LangGraph raises before it sends that step's "values", so keep the step here.
        for node, update in pending:
            merged = {**before, **update} if isinstance(before, dict) and isinstance(update, dict) else before
            steps.append({"node": node, "update": copy.deepcopy(update), "before": before, "after": merged})
    final = steps[-1]["after"] if steps else (initial or {})
    return {"initial": initial or {}, "steps": steps, "final": final, "error": error, "interrupts": interrupts}


# ---------------------------------------------------------------------------
# 2. Draw the graph (Graphviz DOT, which Streamlit draws for us)
# ---------------------------------------------------------------------------

def group_supersteps(steps: list[dict]) -> list[list[dict]]:
    """Group steps that ran in the same LangGraph step. Nodes in one group ran in parallel.

    LangGraph runs the nodes of one step together and then reports the state once, so those nodes
    share the same "before" snapshot. In every chapter before 8 each group has a single node."""
    groups: list[list[dict]] = []
    for step in steps:
        if groups and groups[-1][-1]["before"] is step["before"]:
            groups[-1].append(step)
        else:
            groups.append([step])
    return groups


# Colours for the graph picture, one set per theme. Everything else in the apps follows Streamlit's theme.
_LIGHT = {
    "lit": 'fillcolor="#d5eeee", color="#207a7a", fontcolor="#123b3b", penwidth=2',
    "dim": 'fillcolor="#f3f4f6", color="#c9ced6", fontcolor="#8a93a0", penwidth=1',
    "plain": 'fillcolor="#ffffff", color="#5b6b7c", fontcolor="#1f2a37", penwidth=1.2',
    "paused": 'fillcolor="#fdf0d0", color="#b7791f", fontcolor="#6b4410", penwidth=2.2',
    "edge": "#8794a3", "edge_lit": "#207a7a", "edge_dim": "#d3d8df",
}
_DARK = {
    "lit": 'fillcolor="#14504f", color="#5fd0c8", fontcolor="#e6fffb", penwidth=2',
    "dim": 'fillcolor="#1a212b", color="#39424f", fontcolor="#6f7b8a", penwidth=1',
    "plain": 'fillcolor="#1a212b", color="#8b98a8", fontcolor="#e6edf3", penwidth=1.2',
    "paused": 'fillcolor="#4a3410", color="#f0b84a", fontcolor="#ffe8b8", penwidth=2.2',
    "edge": "#8b98a8", "edge_lit": "#5fd0c8", "edge_dim": "#2d3541",
}


def is_dark_theme() -> bool:
    """True when the app is showing Streamlit's dark theme (older Streamlit versions: always False)."""
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


def graph_dot(graph, steps: list[dict] | None = None, finished: bool = True, paused: str | None = None,
              dark: bool = False) -> str:
    """The graph as a picture. If `steps` is given (even an empty list), the path that run took
    is lit up and everything it did not touch is greyed out. `paused` names a node that is
    waiting for a human (chapter 7): it is drawn in amber and the run is not finished.
    `dark` picks the colours that suit Streamlit's dark theme."""
    colours = _DARK if dark else _LIGHT
    drawn = graph.get_graph()
    ran = steps is not None
    # The path is a list of layers. Nodes that ran in the same step, in parallel (chapter 8), share a layer.
    layers: list[list[str]] = [[START_ID]] if ran else []
    for group in group_supersteps(steps or []):
        layers.append([s["node"] for s in group])
    if paused:
        layers.append([paused])
    elif ran and finished:
        layers.append([END_ID])
    lit_nodes = {node for layer in layers for node in layer}
    lit_edges = {(a, b) for before, after in zip(layers, layers[1:]) for a in before for b in after}

    def label(node_id: str) -> str:
        return {START_ID: "START", END_ID: "END"}.get(node_id, node_id)

    lines = [
        "digraph G {",
        '  rankdir=TB; bgcolor="transparent"; nodesep=0.45; ranksep=0.4;',
        '  node [fontname="Helvetica", fontsize=12, shape=box, style="rounded,filled", margin="0.18,0.08"];',
        f'  edge [fontname="Helvetica", fontsize=10, color="{colours["edge"]}", fontcolor="{colours["edge"]}", arrowsize=0.8];',
    ]
    for node_id in drawn.nodes:
        style = colours["plain"] if not ran else (colours["lit"] if node_id in lit_nodes else colours["dim"])
        if node_id == paused:
            style = colours["paused"]
        shape = ', shape=oval' if node_id in (START_ID, END_ID) else ""
        lines.append(f'  "{node_id}" [label="{label(node_id)}", {style}{shape}];')
    for edge in drawn.edges:
        attrs = []
        if edge.conditional:
            attrs.append("style=dashed")
        if edge.data:
            attrs.append(f'label="{str(edge.data).replace(chr(34), "")}"')
        if ran:
            lit = (edge.source, edge.target) in lit_edges
            attrs.append(f'color="{colours["edge_lit"]}", penwidth=2.2' if lit else f'color="{colours["edge_dim"]}"')
        lines.append(f'  "{edge.source}" -> "{edge.target}"' + (f' [{", ".join(attrs)}]' if attrs else "") + ";")
    lines.append("}")
    return "\n".join(lines)


def graph_size_control() -> None:
    """A "Graph size" slider in the sidebar. Call it once near the top of an app.

    It zooms every graph picture on the page, text included, the way a browser zoom does."""
    percent = st.sidebar.slider("Graph size", min_value=50, max_value=200, value=100, step=10, format="%d%%",
                                key="graph_scale", help="Makes the graph picture bigger or smaller. 100% is the normal size.")
    st.sidebar.markdown(
        f"<style>[data-testid='stGraphVizChart'] svg {{ zoom: {percent / 100}; }}</style>", unsafe_allow_html=True)
    improve_contrast()


# Streamlit's own code colours and captions are pale in the light theme (braces about 3.4:1, JSON keys 2.7:1; 4.5:1 is the
# readable minimum). These darker ones all pass 4.5:1 on the code block's light grey background.
_LIGHT_CODE_CSS = """<style>
[data-testid="stCode"] .token.punctuation, [data-testid="stCode"] .token.operator { color: #4b5563 !important; }
[data-testid="stCode"] .token.property, [data-testid="stCode"] .token.attr-name { color: #0550ae !important; }
[data-testid="stCode"] .token.string, [data-testid="stCode"] .token.char { color: #0b6e3f !important; }
[data-testid="stCode"] .token.number, [data-testid="stCode"] .token.boolean, [data-testid="stCode"] .token.constant { color: #a8420c !important; }
[data-testid="stCode"] .token.keyword, [data-testid="stCode"] .token.important { color: #b3231e !important; }
[data-testid="stCode"] .token.function, [data-testid="stCode"] .token.decorator, [data-testid="stCode"] .token.annotation { color: #6f42c1 !important; }
[data-testid="stCode"] .token.class-name, [data-testid="stCode"] .token.builtin, [data-testid="stCode"] .token.namespace, [data-testid="stCode"] .token.type { color: #0e6a73 !important; }
[data-testid="stCode"] .token.comment { color: #5b6573 !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #4b5563 !important; opacity: 1 !important; }
</style>"""


def improve_contrast() -> None:
    """Make code and small grey caption text readable in the light theme. The dark theme is already fine."""
    if not is_dark_theme():
        st.sidebar.markdown(_LIGHT_CODE_CSS, unsafe_allow_html=True)


def show_graph(graph, steps: list[dict] | None = None, finished: bool = True, paused: str | None = None) -> None:
    """Draw the graph in the colours of the current theme.

    width="content" draws the picture at its natural size, so it does not stretch to fill its column
    and does not shrink (with its text) when the browser window gets narrower. The "Graph size"
    slider (graph_size_control) then zooms it."""
    st.graphviz_chart(graph_dot(graph, steps, finished=finished, paused=paused, dark=is_dark_theme()), width="content")


# ---------------------------------------------------------------------------
# 3. Show what each step changed
# ---------------------------------------------------------------------------

def _short(value: Any, limit: int = 70) -> str:
    text = value if isinstance(value, str) else repr(value)
    text = text.replace("|", "\\|").replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def show_state_step(number: int, step: dict) -> None:
    """One step as a before / after table. Changed fields are in bold."""
    before, after = step["before"], step["after"]
    rows = ["| field | before | after |", "|---|---|---|"]
    for key in dict.fromkeys([*before, *after]):
        old, new = before.get(key, "(not set)"), after.get(key, "(not set)")
        if key not in before or old != new:
            rows.append(f"| **{key}** | {_short(old)} | **{_short(new)}** |")
        else:
            rows.append(f"| {key} | {_short(old)} | {_short(new)} |")
    with st.container(border=True):
        st.markdown(f"**Step {number}: `{step['node']}`**")
        st.markdown("\n".join(rows))


def message_text(message) -> str:
    """The text of a chat message, whatever shape the model returned it in."""
    content = message.content
    if isinstance(content, list):
        content = "".join(part.get("text", "") if isinstance(part, dict) else str(part) for part in content)
    return str(content).strip()


def describe_message(message) -> str:
    """One line describing a message: who sent it and what it says or asks for."""
    if message.type == "ai" and getattr(message, "tool_calls", None):
        calls = ", ".join(
            f"{c['name']}({', '.join(f'{k}={v!r}' for k, v in c['args'].items())})" for c in message.tool_calls)
        return f"Assistant asks to run `{calls}`"
    who = {"human": "You said", "ai": "Assistant said", "tool": "Tool returned"}.get(message.type, message.type)
    return f"{who}: {message_text(message) or '(empty)'}"


def show_message_steps(steps: list[dict]) -> None:
    """For chat graphs: which node ran, and which messages it added to the conversation."""
    for number, step in enumerate(steps, 1):
        added = step["update"].get("messages", []) if isinstance(step["update"], dict) else []
        with st.container(border=True):
            st.markdown(f"**Step {number}: `{step['node']}`** added {len(added)} message{'s' if len(added) != 1 else ''}")
            for message in added:
                st.markdown(f"- {describe_message(message)}")


def show_json(data: Any) -> None:
    """Show data as JSON in a code block. Easier to read than st.json, which draws its braces and
    keys in pale grey in the light theme."""
    st.code(json.dumps(data, indent=2, default=str), language="json")


def tool_spec(tool) -> dict:
    """What the model is actually shown about a tool: a name, a description and its inputs.
    (This is built from your function's name, its docstring and its type hints.)"""
    from langchain_core.utils.function_calling import convert_to_openai_tool
    return convert_to_openai_tool(tool)["function"]


# ---------------------------------------------------------------------------
# 4. Show the code
# ---------------------------------------------------------------------------

def show_source(module: ModuleType, title: str = "The code behind this chapter") -> None:
    """The chapter's graph.py, in full, next to the result it produced."""
    with st.expander(title):
        st.code(inspect.getsource(module), language="python")
