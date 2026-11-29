"""
Chapter 7, visual: the graph pauses before a trade, and a human decides.

Run from the 06_Langraph folder (needs GROQ_API_KEY in a .env file):
    uv run streamlit run 7_HITL/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

import graph as chapter
from visual_common.trace import graph_size_control, show_graph, llm_or_stop, message_text, run_with_trace, show_message_steps, show_source

st.set_page_config(page_title="Chapter 7: Human in the loop", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 7: Human in the loop")
st.markdown("Looking up a price is harmless. Buying stock is not. The graph pauses before the trade and waits for you. "
            "Script: `7_HITL.py`")

llm_or_stop(chapter)


def start_over() -> None:
    st.session_state.update(
        graph=chapter.build_graph(st.session_state["llm"], MemorySaver()),
        chat=[], pending=None, paused_at=None, audit=[], turn={"steps": [], "error": None},
        queued=None, decision=None, order_no=0)


if "graph" not in st.session_state:
    start_over()

graph = st.session_state["graph"]
config = {"configurable": {"thread_id": chapter.THREAD_ID}}  # a paused graph needs a thread_id to be found again


def after_run(trace: dict) -> None:
    """Called after every run. Either the graph finished, or it paused and is waiting for a person."""
    st.session_state["turn"]["steps"] += trace["steps"]
    st.session_state["turn"]["error"] = trace["error"]
    if trace["error"] is not None:
        st.session_state["pending"] = None
        st.session_state["chat"].append({"role": "error", "text": f"{type(trace['error']).__name__}: {trace['error']}"})
    elif trace["interrupts"]:
        st.session_state["pending"] = trace["interrupts"][0].value  # what buy_stocks passed to interrupt(...)
        st.session_state["order_no"] += 1
        waiting = graph.get_state(config).next
        st.session_state["paused_at"] = waiting[0] if waiting else None
    else:
        st.session_state["pending"] = None
        st.session_state["chat"].append({"role": "assistant", "text": message_text(trace["final"]["messages"][-1])})


def decide(action: str) -> None:
    """Button callback: turn the person's click into the answer the graph is waiting for."""
    number = st.session_state["order_no"]
    payload = {"action": action}
    if action == "edit":
        payload.update(quantity=int(st.session_state[f"qty-{number}"]), total_price=float(st.session_state[f"price-{number}"]))
    st.session_state["decision"] = payload


with st.sidebar:
    waiting = st.session_state["pending"] is not None
    st.button("Start over", on_click=start_over)
    st.markdown("**The script's two steps**")
    st.caption("Ask them in this order.")
    for number, text in enumerate(["What is the current price of 10 MSFT stocks?", "Buy 10 MSFT stocks at current price."], 1):
        st.button(f"{number}. {text}", key=f"q{number}", disabled=waiting,
                  on_click=lambda t=text: st.session_state.update(queued=t))

typed = st.chat_input("Ask for a price, or ask to buy", disabled=st.session_state["pending"] is not None)
question = typed or st.session_state["queued"]
st.session_state["queued"] = None

# ---- 1. a new question ----
if question:
    st.session_state["chat"].append({"role": "user", "text": question})
    st.session_state["turn"] = {"steps": [], "error": None}
    with st.spinner("Running until the graph finishes or pauses..."):
        after_run(run_with_trace(graph, {"messages": [{"role": "user", "content": question}]}, config))
    st.rerun()  # the sidebar and chat box were drawn before this run: redraw them with the new state

# ---- 2. a decision from the person ----
decision = st.session_state["decision"]
if decision:
    st.session_state["decision"] = None
    order = st.session_state["pending"]
    st.session_state["pending"] = None
    messages_before = len(st.session_state["chat"])
    with st.spinner("Resuming the graph with your answer..."):
        after_run(run_with_trace(graph, Command(resume=decision), config))   # <- the one line that resumes
    finished = len(st.session_state["chat"]) > messages_before   # false if the graph paused again
    st.session_state["audit"].append({
        "order asked for": f"{order['quantity']} x {order['symbol']} for ${order['total_price']:,.2f}",
        "your decision": decision["action"],
        "result": st.session_state["chat"][-1]["text"] if finished else "waiting for another decision",
    })
    st.rerun()

# ---- the conversation ----
if not st.session_state["chat"] and st.session_state["pending"] is None:
    st.info("Start with the first question in the sidebar, then the second. The second one makes the graph pause.")
for item in st.session_state["chat"]:
    if item["role"] == "error":
        st.error(item["text"])
    else:
        with st.chat_message(item["role"]):
            st.markdown(item["text"])

# ---- the approval card ----
pending = st.session_state["pending"]
if pending is not None:
    number = st.session_state["order_no"]
    with st.chat_message("assistant"):
        st.markdown("I have prepared an order. It needs your approval before anything happens.")
    with st.container(border=True):
        st.markdown("### The graph is paused, waiting for you")
        st.write(pending["prompt"])
        quantity_col, price_col = st.columns(2)
        quantity_col.number_input("Quantity", min_value=1, value=int(pending["quantity"]), step=1, key=f"qty-{number}")
        price_col.number_input("Total price (USD)", min_value=0.0, value=float(pending["total_price"]), step=10.0, key=f"price-{number}")
        confirm_col, edit_col, cancel_col = st.columns(3)
        confirm_col.button("Confirm as asked", type="primary", on_click=decide, args=("confirm",), width="stretch")
        edit_col.button("Save my edit", on_click=decide, args=("edit",), width="stretch")
        cancel_col.button("Cancel the order", on_click=decide, args=("cancel",), width="stretch")

# ---- what happened ----
turn = st.session_state["turn"]
if turn["steps"]:
    st.subheader("What happened on this question")
    left, right = st.columns([4, 6], gap="large")
    with left:
        show_graph(graph, turn["steps"], finished=pending is None and turn["error"] is None,
                   paused=st.session_state["paused_at"] if pending is not None else None)
        st.caption("Coloured boxes and arrows are the path taken. Amber is paused, waiting for a person. Grey did not run.")
    with right:
        show_message_steps(turn["steps"])
        if pending is not None:
            st.warning(f"**Paused at `{st.session_state['paused_at']}`.** The tool started, reached `interrupt(...)`, "
                       "and stopped. Nothing has been bought. The graph's state is saved under this conversation's thread_id.")

with st.expander("What is saved while the graph waits"):
    snapshot = graph.get_state(config)
    st.markdown(f"`thread_id = {chapter.THREAD_ID!r}`. Messages saved: **{len(snapshot.values.get('messages', []))}**. "
                f"Node waiting to run: **{', '.join(snapshot.next) if snapshot.next else 'none'}**.")
    st.caption("This lives in the program's memory (`MemorySaver`). Restart the app while a trade waits and it is lost. "
               "A real system would store it in a database, so the approval can come minutes or days later, "
               "from a different person on a different machine.")

if st.session_state["audit"]:
    st.subheader("Audit trail")
    st.caption("Every decision a person made, next to what the agent wanted to do.")
    st.table(st.session_state["audit"])

with st.expander("What happens when you click"):
    st.markdown(
        "1. **Run.** The graph runs until `buy_stocks` reaches `interrupt(...)`. The run returns early, with the question inside.\n"
        "2. **Pause.** The state is saved under the `thread_id`. Nothing else runs.\n"
        "3. **Resume.** Your click becomes `Command(resume={...})`, sent with the same `thread_id`.\n"
        "4. **Replay the node.** The `buy_stocks` tool runs again *from the top*. This time `interrupt(...)` does not pause. "
        "It returns your answer, and the tool carries on.\n\n"
        "Because of step 4, anything you put before `interrupt(...)` runs twice. Keep it free of side effects."
    )

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Ask the second question and **Confirm**. Then ask it again and **Cancel**. Compare the two audit rows.\n"
        "- Ask again and use **Save my edit** with a smaller quantity. Which quantity did the agent buy, yours or the model's?\n"
        "- While the graph is paused, look at **What is saved**. What would be lost if the app restarted now?\n"
        "- In `graph.py`, move a `print()` above the `interrupt(...)` line in `buy_stocks`. How many times does it print per order, and why?"
    )

st.info(
    "**What this does not do.** One person on one machine, no login, an audit trail that disappears when the app stops, "
    "and no way for a second person to review remotely. How do you put the same approve, edit or cancel flow behind a "
    "real API, with real authentication and full tracing? Look at `07_Observability_Evaluation_Authentication`. "
    "To see these pieces working together in two complete projects, go to Chapters 8 and 9."
)
