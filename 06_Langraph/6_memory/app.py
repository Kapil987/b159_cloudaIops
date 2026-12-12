"""
Chapter 6, visual: two people, one agent, one memory per conversation.

Run from the 06_Langraph folder (needs GROQ_API_KEY in a .env file):
    uv run streamlit run 6_memory/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import graph as chapter
import streamlit as st
from langgraph.checkpoint.memory import MemorySaver

from visual_common.trace import (
    describe_message,
    graph_size_control,
    llm_or_stop,
    message_text,
    run_with_trace,
    show_graph,
    show_message_steps,
    show_source,
)

st.set_page_config(page_title="Chapter 6: Memory", layout="wide")
graph_size_control()  # the sidebar slider that sizes every graph picture

st.title("Chapter 6: Memory")
st.markdown("Priya and Arjun use the same agent. The checkpointer keeps a separate conversation for each `thread_id`. "
            "Notebook: `6_memory.ipynb`")

llm_or_stop(chapter)  # the model, or a clear message if GROQ_API_KEY is missing


def start_over() -> None:
    """One graph WITH memory and one WITHOUT, both built from the same build_graph()."""
    llm = st.session_state["llm"]
    st.session_state["graphs"] = {"memory": chapter.build_graph(llm, MemorySaver()), "plain": chapter.build_graph(llm)}
    st.session_state["chats"] = {name: [] for name in chapter.THREADS}
    st.session_state["last"] = None
    st.session_state["queued"] = None


if "graphs" not in st.session_state:
    start_over()

graphs, chats = st.session_state["graphs"], st.session_state["chats"]

# ---- sidebar: who is typing, and is memory on? ----
with st.sidebar:
    persona = st.radio("Who is typing?", list(chapter.THREADS), horizontal=True)
    remember = st.toggle("Remember the conversation", value=True,
                         help="On: the graph is compiled with a checkpointer. Off: every question starts from nothing.")
    st.button("Start over", on_click=start_over)

    st.markdown("**Questions from the notebook**")
    st.caption("Ask them in this order. The second one only works if the agent remembers the first.")
    NOTEBOOK_QUESTIONS = {
        "Priya": ["I want to buy 20 AMZN stocks using current price. Then 15 MSFT. What will be the total cost?",
                  "Using the current price tell me the total price of 10 RIL stocks and add it to previous total cost"],
        "Arjun": ["Tell me the current price of 5 AAPL stocks.",
                  "Tell me the current price of 5 MSFT stocks and add it to previous total"],
    }
    for name, questions in NOTEBOOK_QUESTIONS.items():
        for number, text in enumerate(questions, 1):
            st.button(f"{name} {number}: {text[:34]}…", key=f"q-{name}-{number}", help=text,
                      on_click=lambda n=name, t=text: st.session_state.update(queued=(n, t)))

typed = st.chat_input(f"Message as {persona}")
if typed:
    st.session_state["queued"] = (persona, typed)

# ---- run the queued question (before drawing, so the page shows the new answer) ----
queued = st.session_state.get("queued")
if queued:
    st.session_state["queued"] = None
    who, text = queued
    graph = graphs["memory" if remember else "plain"]
    config = {"configurable": {"thread_id": chapter.THREADS[who]}} if remember else None
    chats[who].append({"role": "user", "text": text})
    with st.spinner(f"{who}'s question is running..."):
        trace = run_with_trace(graph, {"messages": [{"role": "user", "content": text}]}, config)
    if trace["error"] is not None:
        chats[who].append({"role": "error", "text": f"{type(trace['error']).__name__}: {trace['error']}"})
    else:
        chats[who].append({"role": "assistant", "text": message_text(trace["final"]["messages"][-1]), "remembered": remember})
    st.session_state["last"] = {"who": who, "trace": trace, "remembered": remember, "graph": graph}

# ---- two conversations, side by side ----
columns = st.columns(len(chapter.THREADS), gap="large")
for column, (name, thread_id) in zip(columns, chapter.THREADS.items()):
    with column:
        st.subheader(name)
        st.caption(f"thread_id: `{thread_id}`")
        with st.container(height=380, border=True):
            if not chats[name]:
                st.write("Nothing yet. Ask something as " + name + ".")
            for item in chats[name]:
                if item["role"] == "error":
                    st.error(item["text"])
                    continue
                with st.chat_message(item["role"]):
                    st.markdown(item["text"])
                    if item["role"] == "assistant" and not item["remembered"]:
                        st.caption("answered with memory off")

if not remember:
    st.warning("Memory is off. Each question now runs on its own, like `graph.invoke(...)` in chapter 5. "
               "Ask the second notebook question and see what the agent does with 'previous total'.")

# ---- what just happened ----
last = st.session_state.get("last")
if last:
    st.subheader(f"What happened on {last['who']}'s last question")
    left, right = st.columns([4, 6], gap="large")
    with left:
        show_graph(last["graph"], last["trace"]["steps"], finished=last["trace"]["error"] is None)
        st.caption("Coloured boxes and arrows are the path taken. A tool question goes chatbot, tools, chatbot.")
    with right:
        show_message_steps(last["trace"]["steps"])

# ---- inside the checkpointer ----
with st.expander(f"Inside the memory: {persona}'s thread"):
    config = {"configurable": {"thread_id": chapter.THREADS[persona]}}
    saved = graphs["memory"].get_state(config).values.get("messages", [])
    checkpoints = list(graphs["memory"].get_state_history(config))
    st.markdown(f"`thread_id = {chapter.THREADS[persona]!r}`: **{len(saved)} messages** saved, "
                f"in **{len(checkpoints)} checkpoints** (LangGraph saves a snapshot after each step).")
    if saved:
        st.markdown("\n".join(f"{i}. {describe_message(m)}" for i, m in enumerate(saved, 1)))
    else:
        st.write("Nothing saved for this thread yet (or memory was off).")
    st.caption("Next time this `thread_id` is used, the graph starts from these messages. "
               "A different `thread_id` starts from none.")

show_source(chapter)

with st.sidebar.expander("Try this", expanded=True):
    st.markdown(
        "- Ask Priya 1, then Arjun 1, then Priya 2. Does Priya 2 get Arjun's AAPL numbers mixed in?\n"
        "- Turn memory off and ask Priya 2 again. What does the agent say about the 'previous total'?\n"
        "- Open **Inside the memory** for each person. How many messages did one tool question add?"
    )

st.info(
    "**What this agent can do now:** look up prices, loop over tools, and remember each person's conversation. "
    "**The next worry:** today's only tool *reads* a price. A tool that *buys* stock changes the real world, "
    "and nobody should let a model do that unchecked. "
    "Chapter 7 adds a pause where a human approves, edits or cancels the action."
)
